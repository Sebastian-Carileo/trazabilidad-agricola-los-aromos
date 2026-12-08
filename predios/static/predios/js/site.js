document.addEventListener("DOMContentLoaded", () => {
    document
        .querySelectorAll('input[type="date"], input.vDateField')
        .forEach((input) => {
            const controls = document.createElement("span");
            controls.className = "date-input-controls";
            input.parentNode.insertBefore(controls, input);

            const todayButton = document.createElement("button");
            todayButton.className = "button date-today-button";
            todayButton.type = "button";
            todayButton.textContent = "Fecha de hoy";
            todayButton.setAttribute("aria-label", "Ingresar la fecha de hoy");
            todayButton.addEventListener("click", () => {
                const today = new Date();
                input.value = [
                    today.getFullYear(),
                    String(today.getMonth() + 1).padStart(2, "0"),
                    String(today.getDate()).padStart(2, "0"),
                ].join("-");
                input.dispatchEvent(new Event("input", { bubbles: true }));
                input.dispatchEvent(new Event("change", { bubbles: true }));
            });

            controls.append(todayButton, input);
        });

    const backButton = document.querySelector("[data-history-back]");
    if (backButton) {
        backButton.addEventListener("click", () => {
            const previousPage = document.referrer;
            if (
                previousPage &&
                new URL(previousPage).origin === window.location.origin
            ) {
                window.history.back();
                return;
            }

            window.location.assign(backButton.dataset.fallbackUrl);
        });
    }
});
