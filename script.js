async function getRecommendations() {
    const query = document.getElementById("query").value;

    if (!query) {
        alert("Please enter a job description");
        return;
    }

    try {
        const response = await fetch("http://127.0.0.1:5000/recommend", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                query: query,
                k: 5
            })
        });

        if (!response.ok) {
            throw new Error("Backend error");
        }

        const data = await response.json();

        const resultDiv = document.getElementById("result");
        resultDiv.innerHTML = "";

        if (data.results.length === 0) {
            resultDiv.innerHTML = "<p>No recommendations found</p>";
            return;
        }

        data.results.forEach(item => {
            const p = document.createElement("p");
            p.innerHTML = `<b>${item.assessment_name}</b><br>
                           <a href="${item.url}" target="_blank">${item.url}</a>`;
            resultDiv.appendChild(p);
            resultDiv.appendChild(document.createElement("hr"));
        });

    } catch (error) {
        console.error(error);
        alert("Backend not responding");
    }
}
