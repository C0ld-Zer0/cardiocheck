const answerBox = document.getElementById("assistant-answer");
const questionInput = document.getElementById("question");
const allButtons = document.querySelectorAll(".assistant-button");

async function askAssistant(mode, question) {
    answerBox.textContent = "Помощник готовит ответ...";
    allButtons.forEach(function (b) { b.disabled = true; });

    try {
        const response = await fetch("/api/assistant", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ mode: mode, question: question }),
        });
        const result = await response.json();
        // textContent показывает текст как есть и не выполняет HTML-код
        answerBox.textContent = result.answer || result.error || "Не удалось получить ответ.";
    } catch (error) {
        answerBox.textContent = "Не удалось связаться с сервером. Проверьте, что сайт запущен.";
    }

    allButtons.forEach(function (b) { b.disabled = false; });
}

document.getElementById("btn-explain").addEventListener("click", function () {
    askAssistant("explain", "");
});

document.getElementById("btn-plan").addEventListener("click", function () {
    askAssistant("plan", "");
});

document.getElementById("btn-ask").addEventListener("click", function () {
    askAssistant("chat", questionInput.value);
});

questionInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
        askAssistant("chat", questionInput.value);
    }
});

document.querySelectorAll(".chip").forEach(function (chip) {
    chip.addEventListener("click", function () {
        askAssistant("chat", chip.dataset.question);
    });
});