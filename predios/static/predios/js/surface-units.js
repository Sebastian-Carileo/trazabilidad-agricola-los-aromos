const initializeSurfaceUnits = () => {
    const units = {
        m2: { factor: 1, min: "0.01", step: "0.01" },
        ha: { factor: 10000, min: "0.000001", step: "0.000001" },
    };

    document.querySelectorAll("form").forEach((form) => {
        const surfaceInput = form.querySelector("[data-surface-input]");
        const unitInput = form.querySelector("[data-surface-unit]");
        if (!surfaceInput || !unitInput) {
            return;
        }

        const getUnit = (value) => units[value] ? value : "m2";
        let currentUnit = getUnit(unitInput.value);

        const updateConstraints = (unit) => {
            surfaceInput.min = units[unit].min;
            surfaceInput.step = units[unit].step;
        };

        updateConstraints(currentUnit);
        unitInput.addEventListener("change", () => {
            const nextUnit = getUnit(unitInput.value);
            const currentValue = Number(surfaceInput.value);
            if (surfaceInput.value && Number.isFinite(currentValue)) {
                const squareMeters = currentValue * units[currentUnit].factor;
                const convertedValue = squareMeters / units[nextUnit].factor;
                const decimalPlaces = nextUnit === "ha" ? 6 : 2;
                surfaceInput.value = convertedValue.toFixed(decimalPlaces);
            }

            currentUnit = nextUnit;
            updateConstraints(currentUnit);
        });
    });
};

if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initializeSurfaceUnits);
} else {
    initializeSurfaceUnits();
}
