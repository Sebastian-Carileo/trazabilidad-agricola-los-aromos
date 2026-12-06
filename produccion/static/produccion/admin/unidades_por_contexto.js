(function () {
    function filtrarUnidades(idContexto) {
        const contexto = document.getElementById(idContexto);
        const unidad = document.getElementById("id_unidad_medida");

        if (!contexto || !unidad) {
            return;
        }

        function actualizarOpciones() {
            const opcionContexto = contexto.options[contexto.selectedIndex];
            const cultivoId = opcionContexto
                ? (opcionContexto.dataset.cultivo || contexto.value)
                : "";

            Array.from(unidad.options).forEach(function (opcion) {
                if (!opcion.value) {
                    opcion.hidden = false;
                    opcion.disabled = false;
                    return;
                }

                const cultivosPermitidos = (opcion.dataset.cultivos || "").split(",");
                const permitida = !cultivoId || cultivosPermitidos.includes(cultivoId);
                opcion.hidden = !permitida;
                opcion.disabled = !permitida;

                if (!permitida && opcion.selected) {
                    unidad.value = "";
                }
            });
        }

        contexto.addEventListener("change", actualizarOpciones);
        actualizarOpciones();
    }

    function inicializar() {
        filtrarUnidades("id_cultivo");
        filtrarUnidades("id_siembra");
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", inicializar);
    } else {
        inicializar();
    }
})();
