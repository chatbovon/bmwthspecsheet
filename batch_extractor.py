import os
import sys
import json
import time
from dotenv import load_dotenv

# Fix Windows console encoding for Thai characters
sys.stdout.reconfigure(encoding='utf-8')

# Import the core MinerU + Gemini extraction pipeline
# MinerU + Gemini extraction pipeline is imported lazily inside run_batch_extraction()
from pdf_update_classifier import (
    STATUS_LCI_REFRESH_REQUIRED,
    STATUS_REUSED_SAME_GEN,
    classify_brochure_update,
    compare_visual_fingerprints,
    extract_visual_fingerprint,
    match_carry_over_images,
    normalize_model_name,
    reconcile_databases_th_en,
)

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(WORKSPACE_DIR, ".env"), override=True)

def apply_classification_to_result(result, master_specs, custom_specs, filename, target_file=None):
    """
    Classify extracted brochure models (Cases 2/3/4) against master_specs and custom_specs,
    carrying over matched colors on MINOR_UPDATE and clearing stale images on LCI_OR_VISUAL_CHANGE.
    """
    old_entry = next((item for item in master_specs if item.get("pdf_source") == filename), None)
    if old_entry and not result.get("pdf_url") and old_entry.get("pdf_url"):
        result["pdf_url"] = old_entry["pdf_url"]

    old_models_by_norm = {}
    if old_entry:
        for om in old_entry.get("models", []) or []:
            nm = normalize_model_name(om.get("model_name", ""))
            if nm:
                old_models_by_norm[nm] = om

    classification = classify_brochure_update(
        candidate_entry=result,
        master_specs=master_specs,
        custom_specs=custom_specs,
        exclude_pdf_source=filename,
    )

    for model, cls_res in zip(result.get("models", []) or [], classification.get("models", []) or []):
        mname = model.get("model_name", "")
        norm_m = normalize_model_name(mname)
        old_m = old_models_by_norm.get(norm_m)

        # If re-extracting an already-registered brochure (--file) with no prior archive,
        # compare against its own previous entry so verified images are kept iff visual specs match.
        if (
            cls_res.get("case_name") == "BRAND_NEW"
            and target_file
            and old_m
            and isinstance(old_m.get("images"), dict)
            and old_m.get("images")
        ):
            comp = compare_visual_fingerprints(
                extract_visual_fingerprint(old_m),
                extract_visual_fingerprint(model),
            )
            if comp["all_match"]:
                carried = match_carry_over_images(old_m["images"], model)
                model["images"] = carried
                model["image_status"] = STATUS_REUSED_SAME_GEN
                print(f"[CLASSIFY] [{mname}] In-place MINOR_UPDATE -> {STATUS_REUSED_SAME_GEN} (images={len(carried)})")
            else:
                model["images"] = {}
                model["image_status"] = STATUS_LCI_REFRESH_REQUIRED
                print(f"[CLASSIFY] [{mname}] In-place LCI_OR_VISUAL_CHANGE -> {STATUS_LCI_REFRESH_REQUIRED}")
            continue

        model["images"] = cls_res.get("images", {})
        model["image_status"] = cls_res.get("image_status")
        print(
            f"[CLASSIFY] [{mname}] Case {cls_res.get('case_id')} ({cls_res.get('case_name')}) "
            f"-> image_status={model['image_status']} (images={len(model['images'])})"
        )
    return classification


def run_batch_extraction(lang="th", target_file=None):
    if lang == "en":
        auto_folder = "bmw_brochures_auto_en"
        output_file = "bmw_master_specs_en.json"
        compat_file = "bmw_ai_specs_en.json"
        custom_file = "bmw_custom_specs_en.json"
    else:
        auto_folder = "bmw_brochures_auto"
        output_file = "bmw_master_specs.json"
        compat_file = "bmw_ai_specs.json"
        custom_file = "bmw_custom_specs.json"

    if not os.path.exists(auto_folder):
        os.makedirs(auto_folder)

    # Scan PDFs in folder
    pdf_entries = sorted([f for f in os.listdir(auto_folder) if f.lower().endswith(".pdf")])

    if target_file:
        pdf_entries = [f for f in pdf_entries if target_file in f or target_file in os.path.basename(f)]
        if not pdf_entries:
            print(f"[ERROR] Target file '{target_file}' not found in '{auto_folder}'.")
            return

    if not pdf_entries:
        print(f"[WARNING] No PDF files found in '{auto_folder}'.")
        return

    print(f"\n[BATCH] [{lang.upper()}] Found {len(pdf_entries)} PDF files to process in '{auto_folder}'.")

    # Run smart content verification to skip identical brochures
    if not target_file:
        try:
            from verify_pdf_content import verify_and_update
            verify_and_update(lang=lang)
        except Exception as e:
            print(f"[BATCH] [WARNING] Content verification check skipped: {e}")

    # Load master catalog
    master_specs = []
    processed_pdfs = set()

    if os.path.exists(output_file):
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                master_specs = json.load(f)
                if not isinstance(master_specs, list):
                    master_specs = []
                processed_pdfs = {item["pdf_source"] for item in master_specs if "pdf_source" in item}
                print(f"[BATCH] Loaded existing catalog. Already processed: {len(processed_pdfs)} files.")
        except Exception as e:
            print(f"[WARNING] Failed to load existing '{output_file}': {e}")
            master_specs = []

    # Load custom archive catalog for visual-fingerprint predecessor lookup
    custom_specs = []
    if os.path.exists(custom_file):
        try:
            with open(custom_file, 'r', encoding='utf-8') as f:
                custom_specs = json.load(f)
                if not isinstance(custom_specs, list):
                    custom_specs = []
        except Exception as e:
            print(f"[WARNING] Failed to load existing '{custom_file}': {e}")
            custom_specs = []

    # Load live web PDFs list if available (to skip obsolete/stray files during batch run)
    live_pdfs_path = os.path.join(WORKSPACE_DIR, "scratch", "live_web_pdfs.txt")
    live_pdfs = set()
    if os.path.exists(live_pdfs_path):
        try:
            with open(live_pdfs_path, "r", encoding="utf-8") as lf:
                live_pdfs = {line.strip().lower() for line in lf if line.strip()}
        except Exception as e:
            print(f"[WARNING] Could not read live_web_pdfs.txt: {e}")

    success_count = len(processed_pdfs)

    for i, filename in enumerate(pdf_entries, 1):
        if filename in processed_pdfs and not target_file:
            print(f"--- [{i}/{len(pdf_entries)}] Skipping (already processed): {filename} ---")
            continue

        # In automated batch mode, skip files not on live BMW website
        if live_pdfs and not target_file and filename.lower() not in live_pdfs:
            print(f"--- [{i}/{len(pdf_entries)}] Skipping (not in live web brochures list): {filename} ---")
            continue

        pdf_path = os.path.join(auto_folder, filename)
        print(f"\n--- [{i}/{len(pdf_entries)}] Starting MinerU Extraction: {filename} ---")

        # Temporary output path for this specific PDF extraction
        temp_json = os.path.join(WORKSPACE_DIR, f"temp_{filename.rsplit('.', 1)[0]}.json")
        if os.path.exists(temp_json):
            os.remove(temp_json)

        try:
            # Call the MinerU + Gemini extraction pipeline
            from mineru_extractor import run_extraction_pipeline
            run_extraction_pipeline(pdf_path, temp_json, lang)

            # Load the extracted result (dict for single brochure, list[dict] for multi-brochure PDF)
            if os.path.exists(temp_json):
                with open(temp_json, "r", encoding="utf-8") as f:
                    raw_result = json.load(f)

                result_entries = raw_result if isinstance(raw_result, list) else [raw_result]

                # Look up live web pdf_url if available
                live_pdf_url = None
                url_map_file = os.path.join(WORKSPACE_DIR, "scratch", "live_web_pdf_urls.json")
                if os.path.exists(url_map_file):
                    try:
                        with open(url_map_file, "r", encoding="utf-8") as uf:
                            url_map = json.load(uf)
                        if filename in url_map:
                            live_pdf_url = url_map[filename]
                    except Exception as url_err:
                        print(f"[BATCH WARNING] Failed to load pdf_url from {url_map_file}: {url_err}")

                for entry in result_entries:
                    # Ensure pdf_source and source_file are set
                    entry["pdf_source"] = filename
                    entry["source_file"] = filename
                    if live_pdf_url:
                        entry["pdf_url"] = live_pdf_url

                    # Model-agnostic visual-fingerprint update classification (Cases 2/3/4)
                    apply_classification_to_result(
                        result=entry,
                        master_specs=master_specs,
                        custom_specs=custom_specs,
                        filename=filename,
                        target_file=target_file,
                    )

                # If target_file is specified, replace all existing entries for this pdf_source
                if target_file:
                    master_specs = [item for item in master_specs if item.get("pdf_source") != filename]

                master_specs.extend(result_entries)
                success_count += 1

                # Save back to master catalog immediately
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(master_specs, f, ensure_ascii=False, indent=4)

                # Save compatibility file
                with open(compat_file, 'w', encoding='utf-8') as f:
                    json.dump(result_entries[-1] if result_entries else {}, f, ensure_ascii=False, indent=4)

                print(f"[BATCH] Successfully processed and saved: {filename}")
                
                # Auto-commit & push to GitHub after each file if running in GitHub Actions
                if os.environ.get("GITHUB_ACTIONS") == "true":
                    try:
                        import subprocess
                        print(f"[GIT] Committing and pushing progress for {filename}...")
                        subprocess.run(["git", "config", "--global", "user.name", "github-actions[bot]"], check=False)
                        subprocess.run(["git", "config", "--global", "user.email", "github-actions[bot]@users.noreply.github.com"], check=False)
                        
                        # Rebase pull to prevent conflicts
                        subprocess.run(["git", "pull", "--rebase"], check=False)
                        
                        # Stage updated files
                        subprocess.run(["git", "add", output_file], check=False)
                        subprocess.run(["git", "add", "-f", compat_file], check=False)
                        # PDFs are managed by Google Drive sync and workflow fallback, do not force-add to git
                        # subprocess.run(["git", "add", "-f", pdf_path], check=False)
                        
                        # Commit progress
                        subprocess.run(["git", "commit", "-m", f"Auto-update: Processed {filename} [skip ci]"], check=False)
                        
                        # Push changes
                        push_res = subprocess.run(["git", "push"], capture_output=True, text=True, check=False)
                        if push_res.returncode == 0:
                            print(f"[GIT] Successfully committed and pushed progress for: {filename}")
                        else:
                            print(f"[GIT WARNING] Git push failed: {push_res.stderr.strip()}")
                    except Exception as push_err:
                        print(f"[GIT WARNING] Failed to run Git progress push: {push_err}")

                os.remove(temp_json)
            else:
                print(f"[ERROR] Extraction pipeline finished but output file was not created for {filename}")

        except Exception as e:
            print(f"[ERROR] Pipeline crashed on {filename}: {e}")

    print(f"\n[SUCCESS] [{lang.upper()}] Master specs successfully saved to '{output_file}'!")
    print(f"[SUMMARY] Successfully extracted {success_count}/{len(pdf_entries)} files")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="BMW Specsheet Batch Extractor using MinerU")
    parser.add_argument("--lang", type=str, default="th", choices=["th", "en"], help="Language of brochures to extract (th or en)")
    parser.add_argument("--file", "--target", dest="file", type=str, default=None, help="Target specific PDF filename to extract")
    parser.add_argument("--reconcile-th-en", action="store_true", help="Run Dual-Language TH/EN image reconciliation after extraction")
    args = parser.parse_args()
    run_batch_extraction(lang=args.lang, target_file=args.file)
    if args.reconcile_th_en:
        reconcile_databases_th_en(dry_run=False)
