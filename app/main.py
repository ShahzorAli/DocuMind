from fastapi import FastAPI, UploadFile, File
import os
import shutil
import json
from agents.extractor import extract_rfp_data

app = FastAPI()
UPLOAD_FOLDER = "data/rfp_raw/"
OUTPUT_FOLDER = "data/rfp_processed/"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

@app.post("/upload-rfp/")
async def upload_rfp(file: UploadFile = File(...)):
    # Save uploaded PDF
    file_path = os.path.join(UPLOAD_FOLDER, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    rfp_id = file.filename.replace(".pdf", "")
    # Extract RFP data
    extracted_data = extract_rfp_data(file_path, rfp_id)

    # Save JSON
    output_path = os.path.join(OUTPUT_FOLDER, f"{rfp_id}.json")
    with open(output_path, "w") as f:
        json.dump(extracted_data, f, indent=4)

    return {"rfp_id": rfp_id, "extracted_data": extracted_data}
