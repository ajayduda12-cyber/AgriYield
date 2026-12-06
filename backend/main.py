from pathlib import Path
from datetime import datetime
import csv
import io
import math
import re

import joblib
import pandas as pd
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import (
    FileResponse,
    JSONResponse,
    PlainTextResponse,
    StreamingResponse,
)

from db import (
    save_assessment,
    get_assessments,
    delete_assessment,
    get_assessment_by_id,
    get_dashboard_data,
)


# Backend resources stay in this directory; frontend assets are kept separately.
BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
MODEL_PATH = BASE_DIR / "crop_yield_prediction_model.pkl"
DATA_PATH = BASE_DIR / "crop_yield_sample_30000.csv"

# Create the FastAPI application and allow frontend requests.
app = FastAPI(
    title="AgriYield Crop Yield Prediction API",
    description="API for crop yield prediction, autofill, and assessment management.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:5501",
        "http://localhost:5501",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load the trained machine-learning model and sample dataset once at startup.
model = joblib.load(MODEL_PATH)
data = pd.read_csv(DATA_PATH)

# Split Region into District and State for autofill and model input.
region_parts = data["Region"].astype(str).str.split(",", n=1, expand=True)
data["District"] = region_parts[0].str.strip()
data["State"] = region_parts[1].str.strip() if region_parts.shape[1] > 1 else ""
data["State"] = data["State"].str.replace(r"\s+", " ", regex=True)
data["District"] = data["District"].str.replace(r"\s+", " ", regex=True)

MODEL_FEATURES = (
    model.feature_names_in_.tolist()
    if hasattr(model, "feature_names_in_")
    else None
)
NUMERIC_AUTO_FIELDS = [
    "Temperature", "Rainfall", "Humidity", "pH", "Nitrogen",
    "Phosphorus", "Potassium", "Fertilizer", "Pesticide",
]
MIN_GROUP_SIZE = 1


# Read a JSON request body and return a consistent error for invalid input.
async def get_json_object(request: Request):
    try:
        body = await request.json()
    except Exception:
        return None, JSONResponse(
            status_code=400,
            content={"error": "Send valid JSON."},
        )

    if not isinstance(body, dict):
        return None, JSONResponse(
            status_code=400,
            content={"error": "Send a JSON object."},
        )

    return body, None


# Normalize text for case-insensitive comparisons and whitespace matching.
def clean_text(value):
    return re.sub(r"\s+", " ", str(value).strip()).casefold()


# Find the canonical dataset spelling of a requested categorical value.
def find_value(series, requested):
    requested_clean = clean_text(requested)
    matches = series.dropna().astype(str).unique()
    for value in matches:
        if clean_text(value) == requested_clean:
            return value
    return None


# Select historical rows at the most specific level with at least one observation.
def get_match_frame(state, district, soil, crop):
    actual_crop = find_value(data["Crop"], crop)
    actual_soil = find_value(data["Soil Type"], soil)
    actual_state = find_value(data["State"], state)
    actual_district = find_value(data["District"], district)

    if not all([actual_crop, actual_soil, actual_state, actual_district]):
        return None, None

    base = data[data["Crop"].map(clean_text) == clean_text(actual_crop)]
    base_soil = base[
        base["Soil Type"].map(clean_text) == clean_text(actual_soil)
    ]
    exact = base_soil[
        (base_soil["State"].map(clean_text) == clean_text(actual_state))
        & (base_soil["District"].map(clean_text) == clean_text(actual_district))
    ]
    state_soil = base_soil[
        base_soil["State"].map(clean_text) == clean_text(actual_state)
    ]

    levels = [
        (exact, "District + State + Crop + Soil"),
        (state_soil, "State + Crop + Soil"),
        (base_soil, "Crop + Soil"),
        (base, "Crop only"),
    ]

    for frame, label in levels:
        if len(frame) >= MIN_GROUP_SIZE:
            return frame, label

    return None, None


# Serve the main frontend page and its directly referenced static files.
@app.get("/", include_in_schema=False)
@app.get("/index.html", include_in_schema=False)
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/style.css", include_in_schema=False)
def style_file():
    return FileResponse(FRONTEND_DIR / "style.css")


@app.get("/api.js", include_in_schema=False)
def api_script():
    return FileResponse(FRONTEND_DIR / "api.js")


@app.get("/script.js", include_in_schema=False)
def script_file():
    return FileResponse(FRONTEND_DIR / "script.js")


@app.get("/history", include_in_schema=False)
@app.get("/history.html", include_in_schema=False)
def history_page():
    return FileResponse(FRONTEND_DIR / "history.html")


@app.get("/history.js", include_in_schema=False)
def history_script():
    return FileResponse(FRONTEND_DIR / "history.js")


@app.get("/dashboard", include_in_schema=False)
@app.get("/dashboard.html", include_in_schema=False)
def dashboard_page():
    return FileResponse(FRONTEND_DIR / "dashboard.html")


@app.get("/dashboard.js", include_in_schema=False)
def dashboard_script():
    return FileResponse(FRONTEND_DIR / "dashboard.js")


# Return the feature names expected by the loaded machine-learning model.
@app.get("/api/features")
@app.get("/features")
def features():
    if MODEL_FEATURES is None:
        return JSONResponse(
            status_code=500,
            content={"error": "Model feature names unavailable"},
        )
    return {"features": MODEL_FEATURES}


# Return dropdown options and districts filtered by the selected state.
@app.get("/api/options")
def options(state: str = ""):
    states = sorted(data["State"].dropna().unique().tolist())
    crops = sorted(data["Crop"].dropna().unique().tolist())
    soils = sorted(data["Soil Type"].dropna().unique().tolist())
    districts = []

    if state.strip():
        actual_state = find_value(data["State"], state)
        if actual_state:
            districts = sorted(
                data.loc[
                    data["State"].map(clean_text) == clean_text(actual_state),
                    "District",
                ].dropna().unique().tolist()
            )

    return {
        "states": states,
        "districts": districts,
        "crops": crops,
        "soil_types": soils,
        "seasons": sorted(data["Season"].dropna().astype(str).unique().tolist()),
    }


# Validate selections and calculate representative historical inputs.
@app.post("/api/autofill")
async def autofill(request: Request):
    body, error_response = await get_json_object(request)
    if error_response:
        return error_response

    required = ["state", "district", "soil_type", "crop", "season"]
    missing = [
        key for key in required
        if not str(body.get(key, "")).strip()
    ]
    if missing:
        return JSONResponse(
            status_code=400,
            content={"error": "Missing required fields", "missing": missing},
        )

    # Validate the user-selected season against the seasons available in the dataset.
    actual_season = find_value(data["Season"], body["season"])
    if actual_season is None:
        return JSONResponse(
            status_code=400,
            content={"error": "Please select a valid season from the available options."},
        )

    frame, matched_level = get_match_frame(
        body["state"], body["district"], body["soil_type"], body["crop"]
    )
    if frame is None:
        return JSONResponse(
            status_code=404,
            content={
                "error": "Insufficient matching historical records for this crop. Please check selections."
            },
        )

    result = {}
    for column in NUMERIC_AUTO_FIELDS:
        result[column] = round(float(frame[column].median()), 3)

    # Use the season selected by the user instead of automatically choosing the historical mode.
    result["Season"] = actual_season
    # Automatically use the current calendar year for the prediction.
    result["Year"] = datetime.now().year
    result["District"] = str(body["district"]).strip()
    result["State"] = str(body["state"]).strip()
    result["Crop"] = find_value(data["Crop"], body["crop"])
    result["Soil Type"] = find_value(data["Soil Type"], body["soil_type"])
    result["matched_level"] = matched_level
    result["records_used"] = int(len(frame))
    result["notice"] = (
        "Historical dataset estimates, not live weather or soil measurements. "
        "Review and edit before prediction."
    )
    return result


# Validate model inputs and run the trained model to predict crop yield.
@app.post("/api/predict")
@app.post("/predict")
async def predict(request: Request):
    body, error_response = await get_json_object(request)
    if error_response:
        return error_response

    if MODEL_FEATURES is None:
        return JSONResponse(
            status_code=500,
            content={"error": "Model feature names unavailable"},
        )

    normalized = {
        re.sub(r"[^a-z0-9]", "", str(key).lower()): value
        for key, value in body.items()
    }
    values = {}
    missing = []

    for feature in MODEL_FEATURES:
        key = re.sub(r"[^a-z0-9]", "", feature.lower())
        if key in normalized:
            values[feature] = normalized[key]
        else:
            missing.append(feature)

    if missing:
        return JSONResponse(
            status_code=400,
            content={"error": "Missing model inputs", "missing_features": missing},
        )

    numeric_features = data[MODEL_FEATURES].select_dtypes(
        include="number"
    ).columns.tolist()

    for feature in numeric_features:
        try:
            values[feature] = float(values[feature])
            if not math.isfinite(values[feature]):
                return JSONResponse(
                    status_code=400,
                    content={"error": f"{feature} must be a finite number."},
                )
        except (ValueError, TypeError):
            return JSONResponse(
                status_code=400,
                content={"error": f"{feature} must be a valid number."},
            )

    try:
        input_frame = pd.DataFrame(
            [[values[column] for column in MODEL_FEATURES]],
            columns=MODEL_FEATURES,
        )
        prediction = float(model.predict(input_frame)[0])
        return {
            "predicted_yield": round(prediction, 2),
            "unit": "kg/hectare",
        }
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content={"error": f"Prediction failed: {str(exc)}"},
        )


# Validate finance inputs, calculate totals, and save the assessment.
@app.post("/api/save_assessment")
async def save_assessment_api(request: Request):
    body, error_response = await get_json_object(request)
    if error_response:
        return JSONResponse(
            status_code=400,
            content={"error": "Invalid JSON data."},
        )

    required_text = ["state", "district", "soil", "crop"]
    for field in required_text:
        if not str(body.get(field, "")).strip():
            return JSONResponse(
                status_code=400,
                content={"error": f"{field.capitalize()} cannot be empty."},
            )

    required_numbers = ["yield_per_hectare", "area", "price_per_kg"]
    values = {}

    for field in required_numbers:
        if field not in body:
            return JSONResponse(
                status_code=400,
                content={"error": f"Missing field: {field}"},
            )

        try:
            value = float(body[field])
        except (ValueError, TypeError):
            return JSONResponse(
                status_code=400,
                content={"error": f"{field} must be a valid number."},
            )

        if not math.isfinite(value) or value <= 0:
            return JSONResponse(
                status_code=400,
                content={"error": f"{field} must be a positive finite number."},
            )

        values[field] = value

    try:
        production = values["yield_per_hectare"] * values["area"]
        revenue = production * values["price_per_kg"]
        financing = revenue * 0.30

        assessment_data = {
            "state": body["state"].strip(),
            "district": body["district"].strip(),
            "soil": body["soil"].strip(),
            "crop": body["crop"].strip(),
            "yield_per_hectare": values["yield_per_hectare"],
            "area": values["area"],
            "price_per_kg": values["price_per_kg"],
            "total_production": production,
            "gross_revenue": revenue,
            "financing_estimate": financing,
        }

        assessment_id = save_assessment(assessment_data)
        return JSONResponse(
            status_code=201,
            content={
                "message": "Assessment saved successfully",
                "assessment_id": assessment_id,
            },
        )
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content={"error": str(exc)},
        )


# Return saved assessment records for the history page.
@app.get("/api/assessments")
def get_assessments_api():
    try:
        return get_assessments()
    except Exception as exc:
        return JSONResponse(status_code=500, content={"error": str(exc)})


# Export must be registered before the integer-ID routes below.
@app.get("/api/assessments/export")
def export_assessments():
    try:
        records = get_assessments()
        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "ID",
            "State",
            "District",
            "Soil",
            "Crop",
            "Yield (kg/hectare)",
            "Area (hectares)",
            "Total Production (kg)",
            "Gross Revenue (INR)",
            "Financing Estimate (INR)",
            "Created At",
        ])

        for record in records:
            writer.writerow([
                record.get("id"),
                record.get("state"),
                record.get("district"),
                record.get("soil"),
                record.get("crop"),
                record.get("yield_per_hectare"),
                record.get("area"),
                record.get("total_production"),
                record.get("gross_revenue"),
                record.get("financing_estimate"),
                record.get("created_at"),
            ])

        csv_data = output.getvalue()
        output.close()
        return StreamingResponse(
            iter([csv_data]),
            media_type="text/csv",
            headers={
                "Content-Disposition":
                    "attachment; filename=AgriYield_Assessments.csv"
            },
        )
    except Exception as exc:
        return JSONResponse(status_code=500, content={"error": str(exc)})


# Delete a saved assessment using its database ID.
@app.delete("/api/assessments/{assessment_id}")
def delete_assessment_api(assessment_id: int):
    try:
        deleted = delete_assessment(assessment_id)
        if deleted:
            return {"message": "Assessment deleted successfully"}
        return JSONResponse(
            status_code=404,
            content={"error": "Assessment not found"},
        )
    except Exception as exc:
        return JSONResponse(status_code=500, content={"error": str(exc)})


# Retrieve the full detail record for one assessment.
@app.get("/api/assessments/{assessment_id}")
def get_assessment_details_api(assessment_id: int):
    try:
        assessment = get_assessment_by_id(assessment_id)
        if assessment:
            return assessment
        return JSONResponse(
            status_code=404,
            content={"error": "Assessment not found"},
        )
    except Exception as exc:
        return JSONResponse(status_code=500, content={"error": str(exc)})


# Provide crop assessment counts and recent records for the dashboard.
@app.get("/api/dashboard")
def dashboard_api():
    try:
        records = get_dashboard_data()
        crop_counts = {}
        for record in records:
            crop = record["crop"] or "Unknown"
            crop_counts[crop] = crop_counts.get(crop, 0) + 1

        return {
            "crop_counts": crop_counts,
            "recent_assessments": records[:10],
        }
    except Exception as exc:
        return JSONResponse(status_code=500, content={"error": str(exc)})


# Run the FastAPI application with: uvicorn main:app --host 127.0.0.1 --port 8000
