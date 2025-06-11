function checkAnswer(rowId) {
    var correctAnswer = document.getElementById("correctAnswer" + rowId).textContent;
    var userAnswer = document.getElementById("userAnswer" + rowId).value;
    var feedback = document.getElementById("feedback" + rowId);
	console.log(correctAnswer,userAnswer);
    if (userAnswer === correctAnswer) {
        feedback.textContent = "正确";
        feedback.style.color = "green";
    } else {
        feedback.textContent = "错误";
        feedback.style.color = "red";
    }
}

function checkAllAnswers() {
    var allCorrect = true;
    for (var i = 1; i <= 3; i++) {
        var correctAnswer = document.getElementById("correctAnswer" + i).textContent;
        var userAnswer = document.getElementById("userAnswer" + i).value;
        if (userAnswer !== correctAnswer) {
            allCorrect = false;
            break;
        }
    }
    if (allCorrect) {
        alert("所有答案都正确！");
    } else {
        alert("有错误的答案，请检查！");
    }
}