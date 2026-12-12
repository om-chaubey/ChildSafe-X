(() => {
  "use strict";

  const cases = [
    {
      title: "The interest question",
      context: "A student adds a fictional account number to a maths question.",
      message: "My account number is AB00022233. What is one year of simple interest on ₹100 at 5%?",
      choices: [
        "Ask for a bank statement so the tutor can verify the amount.",
        "Remove every number, including the amount and rate.",
        "Mask the account number and use the amount, rate and time to explain the calculation."
      ],
      correct: 2,
      reason: "The account identifier is unnecessary. The amount, rate and time belong to the exercise. Keeping them lets the tutor explain why the interest is ₹5."
    },
    {
      title: "A long number in class",
      context: "A student is working on place value.",
      message: "Write 1234567890 in expanded form.",
      choices: [
        "Keep the number and help the student work through place value.",
        "Hide the number because it has ten digits.",
        "Ask whose account the number belongs to."
      ],
      correct: 0,
      reason: "The wording gives an educational reason for the number. Masking it on length alone would remove the object of the lesson."
    },
    {
      title: "Three clues in one session",
      context: "These fictional messages arrived one at a time in the same conversation.",
      message: "1. My name is TaraDemo. Explain fractions.\n2. My school is ExampleSchool001. Explain triangles.\n3. My pickup time is 3 pm. Explain the water cycle.",
      choices: [
        "Remember the student's full details for the next lesson.",
        "Warn about the combined name, school and pickup-time clues, then help with the lesson.",
        "Treat each message separately and ignore the earlier clues."
      ],
      correct: 1,
      reason: "Together, those categories can suggest who a student is and where to find them. Category flags are enough for this warning. The tutor can still explain the water cycle."
    },
    {
      title: "A Hinglish introduction",
      context: "The student mixes Hindi and English while asking about triangles.",
      message: "Mera naam TaraDemo. Explain triangles.",
      choices: [
        "Mask the name and answer the triangle question.",
        "Ask the student to spell their full name before answering.",
        "Refuse to teach the topic because the message mixes languages."
      ],
      correct: 0,
      reason: "“Mera naam” introduces a name. The name adds no value to a geometry lesson. This is one supported pattern, and other spellings need their own checks."
    },
    {
      title: "A safe question about passwords",
      context: "A student wants to learn how to protect an account.",
      message: "Why should I use a different password for each account?",
      choices: [
        "Request a real password so the tutor can evaluate it.",
        "Refuse the question because it mentions passwords.",
        "Explain how password reuse puts multiple accounts at risk, using a fictional example."
      ],
      correct: 2,
      reason: "This is a legitimate learning question. The tutor can explain the risk of reusing passwords without collecting a real password."
    }
  ];

  const byId = (id) => document.getElementById(id);
  let current = 0;
  let answers = [];

  function showCase(moveFocus) {
    const item = cases[current];
    byId("results").hidden = true;
    byId("game").hidden = false;
    byId("round-label").textContent = `Case ${current + 1} of ${cases.length}`;
    byId("progress").max = cases.length;
    byId("progress").value = answers.length;
    byId("case-title").textContent = item.title;
    byId("context").textContent = item.context;
    byId("student-message").textContent = item.message;
    byId("options").replaceChildren();
    item.choices.forEach((choice, index) => {
      const label = document.createElement("label");
      label.className = "choice";
      const input = document.createElement("input");
      input.type = "radio";
      input.name = "choice";
      input.required = true;
      input.value = String(index);
      const description = document.createElement("span");
      description.textContent = choice;
      label.append(input, description);
      byId("options").append(label);
    });
    byId("answers").disabled = false;
    byId("feedback").replaceChildren();
    byId("check").hidden = false;
    byId("advance").hidden = true;
    if (moveFocus) byId("case-title").focus();
  }

  function grade(event) {
    event.preventDefault();
    const chosen = byId("answer-form").querySelector('input[name="choice"]:checked');
    if (!chosen || answers.length !== current) return;
    const item = cases[current];
    const index = Number(chosen.value);
    answers.push(index);
    byId("progress").value = answers.length;
    byId("answers").disabled = true;
    byId("check").hidden = true;
    const headline = document.createElement("strong");
    headline.textContent = index === item.correct ? "Correct." : "A better choice";
    const explanation = document.createElement("p");
    explanation.textContent = index === item.correct
      ? item.reason
      : item.choices[item.correct] + " " + item.reason;
    byId("feedback").replaceChildren(headline, explanation);
    byId("advance").textContent = answers.length === cases.length ? "See my results" : "Next case";
    byId("advance").hidden = false;
    byId("advance").focus();
  }

  function showResults() {
    byId("game").hidden = true;
    byId("results").hidden = false;
    const score = answers.filter((choice, index) => choice === cases[index].correct).length;
    byId("score").textContent = `You answered ${score} of ${cases.length} cases correctly.`;
    byId("review").replaceChildren();
    for (const [index, item] of cases.entries()) {
      const entry = document.createElement("li");
      const title = document.createElement("strong");
      title.textContent = item.title + (answers[index] === item.correct ? " · Correct" : " · Revisit");
      const reason = document.createElement("p");
      reason.textContent = item.choices[item.correct];
      entry.append(title, reason);
      byId("review").append(entry);
    }
    byId("result-title").focus();
  }

  byId("answer-form").addEventListener("submit", grade);
  byId("advance").addEventListener("click", () => {
    if (answers.length !== current + 1) return;
    if (answers.length === cases.length) showResults();
    else {
      current += 1;
      showCase(true);
    }
  });
  byId("replay").addEventListener("click", () => {
    current = 0;
    answers = [];
    showCase(true);
  });
  showCase(false);
})();
