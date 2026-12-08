(function () {
    function inicializarRegistroCosecha() {
        const formulario = document.querySelector("[data-cosecha-form]");
        if (!formulario) {
            return;
        }

        const siembra = formulario.querySelector("#id_siembra");
        const cantidad = formulario.querySelector("#id_cantidad_cosechada");
        const unidad = formulario.querySelector("#id_unidad_medida");
        const fecha = formulario.querySelector("#id_fecha_cosecha");

        function textoSeleccionado(select, predeterminado) {
            const opcion = select.options[select.selectedIndex];
            return opcion && opcion.value
                ? opcion.textContent.trim()
                : predeterminado;
        }

        function actualizarResumen() {
            const fechaResumen = fecha.value
                ? new Date(`${fecha.value}T00:00:00`).toLocaleDateString("es-CL")
                : "—";

            document.querySelector('[data-summary="siembra"]').textContent =
                textoSeleccionado(siembra, "Sin seleccionar");
            document.querySelector('[data-summary="cantidad"]').textContent =
                cantidad.value || "—";
            document.querySelector('[data-summary="unidad"]').textContent =
                textoSeleccionado(unidad, "");
            document.querySelector('[data-summary="fecha"]').textContent =
                fechaResumen;
        }

        [siembra, cantidad, unidad, fecha].forEach(function (campo) {
            campo.addEventListener("change", actualizarResumen);
            campo.addEventListener("input", actualizarResumen);
        });

        actualizarResumen();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", inicializarRegistroCosecha);
    } else {
        inicializarRegistroCosecha();
    }
})();
