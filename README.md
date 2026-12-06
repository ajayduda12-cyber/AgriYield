# AgriYield — separated frontend and backend

## Project structure

- `frontend/` — HTML, CSS, and JavaScript
- `backend/` — FastAPI API, MySQL helper, trained model, and dataset
- `backend/crop_yield_prediction_model.pkl` — existing trained model (not retrained)
- `backend/crop_yield_sample_30000.csv` — dataset used for historical autofill

## 1. Prepare Python environment (PowerShell)

Open VS Code terminal:

```powershell
cd backend
py -3.13 -m venv myenv
.\myenv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run this once in that terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\myenv\Scripts\Activate.ps1
```

Use the same Python environment for installing packages and starting Uvicorn.

## 2. Prepare MySQL

Open MySQL Workbench and run `backend/schema.sql`.

Set your MySQL password in the same PowerShell terminal (replace the example):

```powershell
$env:AGRIYIELD_DB_USER = "root"
$env:AGRIYIELD_DB_PASSWORD = "YOUR_MYSQL_PASSWORD"
$env:AGRIYIELD_DB_NAME = "agriyield"
```

Optional: set a different host with `$env:AGRIYIELD_DB_HOST`.

The password is read from the environment; it is not stored in `db.py`.

## 3. Start the backend

From the `backend` folder, with `myenv` activated:

```powershell
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Keep this terminal running. Confirm the API docs open at:

`http://127.0.0.1:8000/docs`

## 4. Open the frontend

**Recommended:** open `http://127.0.0.1:8000/` in your browser. FastAPI serves the frontend pages.

**Alternative:** use VS Code Live Server on `frontend/index.html` (normally `http://127.0.0.1:5500`). `api.js` automatically sends API calls to `http://127.0.0.1:8000` when the frontend is served from localhost on a different port. Keep the backend running.

Do not open the HTML by double-clicking it if your browser blocks local-file requests.

## 5. Prediction flow

1. Select state, district, soil type, crop, and season.
2. `/api/autofill` finds historical records and prepares the model's remaining features.
3. `/api/predict` sends all required model features to the existing trained model.
4. Enter farm area and selling price to calculate production, revenue, and the illustrative financing estimate.
5. Save the assessment to MySQL.

The model and its prediction logic are preserved. The sample CSV is used to populate dropdowns and estimate missing numeric inputs.

## Troubleshooting

- If dropdowns show `Forbidden` or non-JSON text, make sure the backend is running at `http://127.0.0.1:8000`. Open the frontend using one of the two methods above.
- If the model raises a scikit-learn version warning/error, recreate the environment and install the pinned `scikit-learn==1.7.2` from `requirements.txt`.
- If saving/history/dashboard reports a database error, check that MySQL Server is running, `schema.sql` was executed, and the password environment variable is set in the same terminal used to start Uvicorn.
- Keep the `.pkl` model and CSV in the `backend` folder. `main.py` loads both relative to its own location.
