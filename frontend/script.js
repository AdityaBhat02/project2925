// Buttons
const beforeBtns = document.getElementById("beforePredictButtons");
const afterBtns = document.getElementById("afterPredictButtons");
const fileInput = document.getElementById("csvFile");
const fileViewBox = document.getElementById("fileViewBox");
const multiResult = document.getElementById("multiResult");

let predictedCSVText = null;


// ---------------------- VIEW FILE ----------------------
document.getElementById("viewBtn").onclick = function () {
    if (!fileInput.files.length) return alert("Please select a file");

    const reader = new FileReader();
    reader.onload = function (e) {
        const rows = e.target.result.split("\n").filter(r => r.trim() !== "");
        let table = "<table>";
        rows.forEach((row, i) => {
            table += "<tr>";
            row.split(",").forEach(col => {
                table += i === 0 ? `<th>${col}</th>` : `<td>${col}</td>`;
            });
            table += "</tr>";
        });
        table += "</table>";
        fileViewBox.innerHTML = table;
    };
    reader.readAsText(fileInput.files[0]);
};


// ---------------------- PREDICT ----------------------
document.getElementById("predictBtn").onclick = async function () {
    if (!fileInput.files.length) return alert("Select CSV first");

    const fd = new FormData();
    fd.append("file", fileInput.files[0]);

    multiResult.innerHTML = "<p>Predicting...</p>";

    try {
        const res = await fetch("http://127.0.0.1:5000/predict", {
            method: "POST",
            body: fd
        });

        const data = await res.json();

        if (!res.ok) {
            multiResult.innerHTML = `<p style='color:red;'>${data.error}</p>`;
            return;
        }

        predictedCSVText = data.predicted_csv;
        multiResult.innerHTML = "<p style='color:green;'>Prediction Completed</p>";

        beforeBtns.style.display = "none";
        afterBtns.style.display = "flex";

    } catch (err) {
        multiResult.innerHTML = `<p style='color:red;'>${err.message}</p>`;
    }
};


// ---------------------- VIEW PREDICTED ----------------------
document.getElementById("viewPredBtn").onclick = function () {
    const rows = predictedCSVText.split("\n").filter(r => r.trim() !== "");
    let table = "<table>";
    rows.forEach((row, i) => {
        table += "<tr>";
        row.split(",").forEach(col => {
            table += i === 0 ? `<th>${col}</th>` : `<td>${col}</td>`;
        });
        table += "</tr>";
    });
    table += "</table>";
    fileViewBox.innerHTML = table;
};


// ---------------------- DOWNLOAD ----------------------
document.getElementById("downloadBtn").onclick = function () {
    window.location.href = "http://127.0.0.1:5000/download_predicted";
};


// ---------------------- PREVIOUS ----------------------
document.getElementById("previousBtn").onclick = function () {
    afterBtns.style.display = "none";
    beforeBtns.style.display = "flex";
    predictedCSVText = null;
    fileViewBox.innerHTML = "";
    multiResult.innerHTML = "";
};


// ---------------------- REFRESH ----------------------
document.getElementById("refreshBtn").onclick = function () {
    fileInput.value = "";
    fileViewBox.innerHTML = "";
    multiResult.innerHTML = "";
    predictedCSVText = null;
    afterBtns.style.display = "none";
    beforeBtns.style.display = "flex";
};
