/* =========================================================
   HAMBURGER MENU  (design only)
   Opens / closes the sidebar. Self-contained: it does not touch
   any of the Learn logic below, and it runs first so it keeps
   working on its own.
========================================================= */

(function () {

    var burger   = document.getElementById("burger");
    var closeBtn = document.getElementById("close");
    var scrim    = document.getElementById("scrim");

    if (!burger || !closeBtn || !scrim) {
        return;
    }

    function toggle(open) {

        document.body.classList.toggle("open", open);

        burger.setAttribute("aria-expanded", String(open));

        burger.setAttribute(
            "aria-label",
            open ? "Close menu" : "Open menu"
        );

        if (open) {
            closeBtn.focus();
        } else {
            burger.focus();
        }
    }

    burger.addEventListener("click", function () {
        toggle(!document.body.classList.contains("open"));
    });

    closeBtn.addEventListener("click", function () {
        toggle(false);
    });

    scrim.addEventListener("click", function () {
        toggle(false);
    });

    addEventListener("keydown", function (e) {
        if (e.key === "Escape" && document.body.classList.contains("open")) {
            toggle(false);
        }
    });

})();


const codeInput = document.getElementById("codeInput");

const explainBtn =
    document.getElementById("explainBtn");

const simulateBtn =
    document.getElementById("simulateBtn");

const explanationSection =
    document.getElementById("explanationSection");

const explanationContainer =
    document.getElementById("explanationContainer");

const simulationSection =
    document.getElementById("simulationSection");

const simulationCode =
    document.getElementById("simulationCode");

const variablesContainer =
    document.getElementById("variablesContainer");

const previousStep =
    document.getElementById("previousStep");

const nextStep =
    document.getElementById("nextStep");

const stepCounter =
    document.getElementById("stepCounter");

const errorMessage =
    document.getElementById("errorMessage");


let simulationSteps = [];
let currentStep = 0;

/* IMPORTANT:
   Keep the program output globally so it doesn't disappear
   when Previous / Next is clicked.
*/
let simulationOutput = "";


/* =========================================================
   ERROR HANDLING
========================================================= */

function showError(message) {

    errorMessage.textContent = message;

    errorMessage.classList.remove("hidden");
}


function hideError() {

    errorMessage.classList.add("hidden");
}


/* =========================================================
   EXPLAIN CODE
========================================================= */

explainBtn.addEventListener(
    "click",
    async function () {

        hideError();

        const code =
            codeInput.value.trim();

        if (!code) {

            showError(
                "Please enter some Python code."
            );

            return;
        }


        explainBtn.disabled = true;

        explainBtn.textContent =
            "Explaining...";


        try {

            const response =
                await fetch(
                    "/learn/explain",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type":
                                "application/json"
                        },

                        body: JSON.stringify({
                            code: code
                        })
                    }
                );


            const data =
                await response.json();


            if (!data.success) {

                showError(data.error);

                return;
            }


            explanationContainer.innerHTML =
                "";


            data.explanations.forEach(
                function (item) {

                    const wrapper =
                        document.createElement(
                            "div"
                        );

                    wrapper.className =
                        "explanation-item";


                    const number =
                        document.createElement(
                            "div"
                        );

                    number.className =
                        "line-number";

                    number.textContent =
                        "Line " + item.line;


                    const content =
                        document.createElement(
                            "div"
                        );


                    const codeLine =
                        document.createElement(
                            "div"
                        );

                    codeLine.className =
                        "code-line";

                    codeLine.textContent =
                        item.code;


                    const explanation =
                        document.createElement(
                            "div"
                        );

                    explanation.className =
                        "explanation-text";

                    explanation.textContent =
                        item.explanation;


                    content.appendChild(
                        codeLine
                    );

                    content.appendChild(
                        explanation
                    );


                    wrapper.appendChild(
                        number
                    );

                    wrapper.appendChild(
                        content
                    );


                    explanationContainer
                        .appendChild(wrapper);
                }
            );


            explanationSection
                .classList
                .remove("hidden");


            explanationSection.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

        }

        catch (error) {

            console.error(error);

            showError(
                "Unable to explain the code."
            );

        }

        finally {

            explainBtn.disabled = false;

            explainBtn.textContent =
                "Explain Code";
        }
    }
);


/* =========================================================
   SIMULATE CODE
========================================================= */

simulateBtn.addEventListener(
    "click",
    async function () {

        hideError();

        const code =
            codeInput.value.trim();


        if (!code) {

            showError(
                "Please enter some Python code."
            );

            return;
        }


        simulateBtn.disabled = true;

        simulateBtn.textContent =
            "Preparing...";


        try {

            const response =
                await fetch(
                    "/learn/simulate",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type":
                                "application/json"
                        },

                        body: JSON.stringify({
                            code: code
                        })
                    }
                );


            const data =
                await response.json();


            if (!data.success) {

                showError(data.error);

                return;
            }


            simulationSteps =
                data.steps || [];


            /*
               IMPORTANT:
               Store the output so it remains available
               when Previous / Next is clicked.
            */
            simulationOutput =
                data.output || "";


            currentStep = 0;


            renderSimulation();


            simulationSection
                .classList
                .remove("hidden");


            simulationSection.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

        }

        catch (error) {

            console.error(error);

            showError(
                "Unable to simulate the code."
            );

        }

        finally {

            simulateBtn.disabled = false;

            simulateBtn.textContent =
                "▶ Simulate";
        }
    }
);


/* =========================================================
   RENDER SIMULATION
========================================================= */

function renderSimulation() {

    simulationCode.innerHTML =
        "";

    variablesContainer.innerHTML =
        "";


    if (simulationSteps.length === 0) {

        simulationCode.innerHTML =
            "<p>No executable steps detected.</p>";

        variablesContainer.innerHTML =
            "<p>No variables detected.</p>";

        stepCounter.textContent =
            "Step 0 / 0";

        previousStep.disabled = true;

        nextStep.disabled = true;

        return;
    }


    /* -----------------------------------------------------
       DISPLAY EXECUTION LINES
    ----------------------------------------------------- */

    simulationSteps.forEach(
        function (step, index) {

            const line =
                document.createElement(
                    "div"
                );

            line.className =
                "sim-line";


            if (index === currentStep) {

                line.classList.add(
                    "active"
                );
            }


            line.textContent =
                step.line +
                "   " +
                step.code;


            simulationCode.appendChild(
                line
            );
        }
    );


    /* -----------------------------------------------------
       CURRENT STEP
    ----------------------------------------------------- */

    const current =
        simulationSteps[currentStep];


    /* -----------------------------------------------------
       VARIABLES
    ----------------------------------------------------- */

    const variables =
        current.variables || {};


    const variableNames =
        Object.keys(variables);


    if (variableNames.length > 0) {

        variableNames.forEach(
            function (name) {

                const variable =
                    document.createElement(
                        "div"
                    );

                variable.className =
                    "variable";


                const variableName =
                    document.createElement(
                        "span"
                    );

                variableName.className =
                    "variable-name";

                variableName.textContent =
                    name;


                const variableValue =
                    document.createElement(
                        "span"
                    );

                variableValue.className =
                    "variable-value";

                variableValue.textContent =
                    variables[name];


                variable.appendChild(
                    variableName
                );

                variable.appendChild(
                    variableValue
                );


                variablesContainer
                    .appendChild(variable);
            }
        );

    } else {

        variablesContainer.innerHTML =
            "<p class='empty-text'>" +
            "No variables created yet." +
            "</p>";
    }


    /* -----------------------------------------------------
       PROGRAM OUTPUT
       
       Keep this visible on every simulation step.
    ----------------------------------------------------- */

    if (simulationOutput.trim()) {

        const outputTitle =
            document.createElement(
                "h3"
            );

        outputTitle.textContent =
            "Output";


        const outputBox =
            document.createElement(
                "pre"
            );

        outputBox.textContent =
            simulationOutput;


        outputBox.style.marginTop =
            "15px";

        outputBox.style.padding =
            "12px";

        outputBox.style.borderRadius =
            "8px";

        outputBox.style.background =
            "#102f35";

        outputBox.style.color =
            "#eaf8f4";

        outputBox.style.overflowX =
            "auto";


        variablesContainer
            .appendChild(outputTitle);

        variablesContainer
            .appendChild(outputBox);
    }


    /* -----------------------------------------------------
       STEP COUNTER
    ----------------------------------------------------- */

    stepCounter.textContent =
        "Step " +
        (currentStep + 1) +
        " / " +
        simulationSteps.length;


    /* -----------------------------------------------------
       BUTTON STATES
    ----------------------------------------------------- */

    previousStep.disabled =
        currentStep === 0;


    nextStep.disabled =
        currentStep ===
        simulationSteps.length - 1;
}


/* =========================================================
   NEXT STEP
========================================================= */

nextStep.addEventListener(
    "click",
    function () {

        if (
            currentStep <
            simulationSteps.length - 1
        ) {

            currentStep++;

            renderSimulation();
        }
    }
);




previousStep.addEventListener(
    "click",
    function () {

        if (currentStep > 0) {

            currentStep--;

            renderSimulation();
        }
    }
);