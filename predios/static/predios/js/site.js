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

    const surfaceAllocation = document.querySelector("[data-surface-allocation]");
    if (surfaceAllocation) {
        const form = surfaceAllocation.closest("form");
        const parentInput = form.querySelector("[data-surface-parent]");
        const surfaceInput = form.querySelector("[data-surface-input]");
        const surfaceUnitInput = form.querySelector("[data-surface-unit]");
        const areaData = JSON.parse(
            document.getElementById("surface-area-data").textContent,
        );
        const availableMessage = surfaceAllocation.querySelector(
            "[data-surface-available]",
        );
        const previewMessage = surfaceAllocation.querySelector(
            "[data-surface-preview]",
        );
        const percentageButtons = surfaceAllocation.querySelectorAll(
            "[data-area-percentage]",
        );
        const surfaceUnits = {
            m2: { factor: 1, precision: 2, label: "m²" },
            ha: { factor: 10000, precision: 6, label: "ha" },
        };
        const percentageFormatter = new Intl.NumberFormat("es-CL", {
            maximumFractionDigits: 2,
        });
        let selectedPercentage = null;

        const renderSurfaceRecommendation = () => {
            const hasParent = Boolean(parentInput.value);
            const available = Number(areaData[parentInput.value] || 0);
            const unit = surfaceUnits[surfaceUnitInput.value] || surfaceUnits.m2;
            const areaFormatter = new Intl.NumberFormat("es-CL", {
                maximumFractionDigits: unit.precision,
            });
            const availableInSelectedUnit = available / unit.factor;

            percentageButtons.forEach((button) => {
                button.disabled = !hasParent || available <= 0;
            });

            if (!hasParent) {
                surfaceInput.removeAttribute("max");
                availableMessage.textContent =
                    "Selecciona un predio o sector para ver la superficie disponible.";
                previewMessage.textContent = "";
                return;
            }

            surfaceInput.max = availableInSelectedUnit.toFixed(unit.precision);
            availableMessage.textContent =
                `Superficie disponible: ` +
                `${areaFormatter.format(availableInSelectedUnit)} ${unit.label}.`;

            if (available <= 0) {
                previewMessage.textContent =
                    "No queda superficie disponible para asignar.";
                return;
            }

            if (selectedPercentage !== null) {
                const availableCents = Math.round(available * 100);
                const recommendationCents = Math.round(
                    availableCents * selectedPercentage / 100,
                );
                const recommendation = Math.min(
                    availableCents,
                    Math.max(1, recommendationCents),
                ) / 100;
                const recommendationInSelectedUnit =
                    recommendation / unit.factor;
                surfaceInput.value = recommendationInSelectedUnit.toFixed(
                    unit.precision,
                );
                previewMessage.textContent =
                    `${selectedPercentage}% del espacio disponible: ` +
                    `${areaFormatter.format(recommendationInSelectedUnit)} ` +
                    `${unit.label}.`;
                return;
            }

            if (!surfaceInput.value) {
                previewMessage.textContent =
                    "Elige un porcentaje o ingresa una superficie manualmente.";
                return;
            }

            const enteredSurface =
                Number(surfaceInput.value) * unit.factor;
            if (enteredSurface > available) {
                previewMessage.textContent =
                    "La superficie ingresada supera el espacio disponible.";
                return;
            }

            const usedPercentage = (enteredSurface / available) * 100;
            previewMessage.textContent =
                `La superficie ingresada utiliza ` +
                `${percentageFormatter.format(usedPercentage)}% ` +
                `del espacio disponible.`;
        };

        percentageButtons.forEach((button) => {
            button.addEventListener("click", () => {
                selectedPercentage = Number(button.dataset.areaPercentage);
                percentageButtons.forEach((percentageButton) => {
                    percentageButton.setAttribute(
                        "aria-pressed",
                        String(percentageButton === button),
                    );
                });
                renderSurfaceRecommendation();
            });
        });

        parentInput.addEventListener("change", renderSurfaceRecommendation);
        surfaceUnitInput.addEventListener("change", renderSurfaceRecommendation);
        surfaceInput.addEventListener("input", () => {
            selectedPercentage = null;
            percentageButtons.forEach((button) => {
                button.setAttribute("aria-pressed", "false");
            });
            renderSurfaceRecommendation();
        });

        renderSurfaceRecommendation();
    }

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
