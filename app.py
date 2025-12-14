import os
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import pandas as pd

from Attrition.backend.predict import predict_bulk, predict_single

app = Flask(__name__)
CORS(app)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
PREDICTED_FILE = os.path.join(UPLOAD_DIR, "predicted_attrition.csv")

# ------------------ BULK CSV PREDICTION ------------------
@app.route("/predict", methods=["POST"])
def predict_route():
    if "file" not in request.files:
        return jsonify({"error": "CSV file missing under 'file'"}), 400

    file = request.files["file"]
    try:
        df = pd.read_csv(file)
    except Exception as e:
        return jsonify({"error": f"Invalid CSV: {e}"}), 400

    try:
        result_df = predict_bulk(df)
        result_df.to_csv(PREDICTED_FILE, index=False)

        return jsonify({
            "message": "Prediction successful",
            "predicted_csv": result_df.to_csv(index=False)
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ------------------ SINGLE USER JSON PREDICTION ------------------
@app.route("/predict_single", methods=["POST"])
def predict_single_route():
    try:
        data = request.get_json(force=True)
    except:
        return jsonify({"error": "Invalid JSON"}), 400

    if not isinstance(data, dict):
        return jsonify({"error": "JSON must be an object"}), 400

    try:
        result = predict_single(data)
        return jsonify({"result": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ------------------ DOWNLOAD PREDICTED FILE ------------------
@app.route("/download_predicted", methods=["GET"])
def download_predicted():
    if not os.path.exists(PREDICTED_FILE):
        return jsonify({"error": "No prediction file exists"}), 404

    return send_file(PREDICTED_FILE, as_attachment=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
