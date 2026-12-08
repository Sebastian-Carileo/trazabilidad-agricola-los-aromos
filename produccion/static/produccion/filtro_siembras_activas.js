(function () {
    function inicializarFiltroUbicacion() {
        const formulario = document.querySelector("[data-sowing-location-filter]");
        if (!formulario) {
            return;
        }

        const predio = formulario.querySelector("#id_predio");
        const sector = formulario.querySelector("#id_sector");
        const campoSector = formulario.querySelector("[data-sector-filter]");
        const opcionesSector = Array.from(sector.options).filter(function (opcion) {
            return opcion.value;
        });

        function actualizarSectores(conservarSeleccion) {
            const sectorSeleccionado = conservarSeleccion ? sector.value : "";
            const predioId = predio.value;

            campoSector.hidden = !predioId;
            sector.replaceChildren(
                new Option(
                    predioId ? "Todos los sectores" : "Selecciona un predio",
                    "",
                ),
            );
            opcionesSector
                .filter(function (opcion) {
                    return opcion.dataset.predioId === predioId;
                })
                .forEach(function (opcion) {
                    sector.add(opcion.cloneNode(true));
                });
            sector.disabled = !predioId;

            if (sectorSeleccionado) {
                sector.value = sectorSeleccionado;
            }
        }

        predio.addEventListener("change", function () {
            actualizarSectores(false);
        });
        actualizarSectores(true);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", inicializarFiltroUbicacion);
    } else {
        inicializarFiltroUbicacion();
    }
})();
