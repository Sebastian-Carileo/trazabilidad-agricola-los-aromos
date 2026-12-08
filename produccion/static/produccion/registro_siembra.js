(function () {
    function inicializarRegistroSiembra() {
        const formulario = document.querySelector("[data-siembra-form]");
        if (!formulario) {
            return;
        }

        const predio = formulario.querySelector("#id_predio");
        const sector = formulario.querySelector("#id_sector");
        const lote = formulario.querySelector("#id_lote");
        const csrfToken = formulario.querySelector(
            'input[name="csrfmiddlewaretoken"]',
        )?.value;
        const errorCarga = formulario.querySelector("[data-cascade-error]");
        let solicitudSectores = 0;
        let solicitudLotes = 0;

        function textoSeleccionado(select, predeterminado) {
            const opcion = select.options[select.selectedIndex];
            return opcion && opcion.value ? opcion.textContent.trim() : predeterminado;
        }

        function actualizarResumen() {
            const campos = {
                predio: textoSeleccionado(predio, "Sin seleccionar"),
                sector: textoSeleccionado(sector, "Sin seleccionar"),
                lote: textoSeleccionado(lote, "Sin seleccionar"),
                cultivo: textoSeleccionado(
                    formulario.querySelector("#id_cultivo"),
                    "Sin seleccionar",
                ),
                unidad: textoSeleccionado(
                    formulario.querySelector("#id_unidad_medida"),
                    "",
                ),
            };
            const cantidad = formulario.querySelector("#id_cantidad_sembrada").value;
            const fecha = formulario.querySelector("#id_fecha_siembra").value;
            const fechaResumen = fecha
                ? new Date(`${fecha}T00:00:00`).toLocaleDateString("es-CL")
                : "—";

            Object.entries(campos).forEach(function ([nombre, valor]) {
                const destino = document.querySelector(
                    `[data-summary="${nombre}"]`,
                );
                if (destino) {
                    destino.textContent = valor;
                }
            });

            document.querySelector('[data-summary="cantidad"]').textContent =
                cantidad || "—";
            document.querySelector('[data-summary="fecha"]').textContent =
                fechaResumen;
        }

        function mostrarError(mensaje) {
            errorCarga.textContent = mensaje;
            errorCarga.hidden = !mensaje;
        }

        function actualizarOpciones(select, results, etiqueta, valorSeleccionado) {
            const opciones = [new Option(etiqueta, "")];
            results.forEach(function (item) {
                opciones.push(new Option(item.nombre, item.id));
            });
            select.replaceChildren(...opciones);
            select.disabled = results.length === 0;
            if (valorSeleccionado) {
                select.value = String(valorSeleccionado);
            }
        }

        async function cargarSectores(predioId, sectorId) {
            const solicitud = ++solicitudSectores;
            solicitudLotes += 1;
            actualizarOpciones(sector, [], "Selecciona un sector", "");
            actualizarOpciones(lote, [], "Selecciona un lote", "");

            if (!predioId) {
                return;
            }

            sector.disabled = true;
            sector.replaceChildren(new Option("Cargando sectores...", ""));
            const url = new URL(
                formulario.dataset.sectoresUrl,
                window.location.origin,
            );
            url.searchParams.set("predio", predioId);

            try {
                const respuesta = await fetch(url, {
                    headers: {
                        Accept: "application/json",
                        "X-CSRFToken": csrfToken,
                    },
                    credentials: "same-origin",
                });
                if (!respuesta.ok) {
                    throw new Error("No se pudieron cargar los sectores.");
                }

                const datos = await respuesta.json();
                if (solicitud !== solicitudSectores) {
                    return;
                }
                actualizarOpciones(
                    sector,
                    datos.results,
                    datos.results.length
                        ? "Selecciona un sector"
                        : "No hay sectores activos",
                    sectorId,
                );
                mostrarError("");
                if (sector.value) {
                    await cargarLotes(sector.value, lote.dataset.selected);
                }
            } catch {
                if (solicitud !== solicitudSectores) {
                    return;
                }
                actualizarOpciones(sector, [], "Error al cargar sectores", "");
                mostrarError("No se pudieron cargar los sectores. Intenta de nuevo.");
            }
        }

        async function cargarLotes(sectorId, loteId) {
            const solicitud = ++solicitudLotes;
            actualizarOpciones(lote, [], "Selecciona un lote", "");

            if (!sectorId) {
                return;
            }

            lote.disabled = true;
            lote.replaceChildren(new Option("Cargando lotes...", ""));
            const url = new URL(
                formulario.dataset.lotesUrl,
                window.location.origin,
            );
            url.searchParams.set("sector", sectorId);

            try {
                const respuesta = await fetch(url, {
                    headers: {
                        Accept: "application/json",
                        "X-CSRFToken": csrfToken,
                    },
                    credentials: "same-origin",
                });
                if (!respuesta.ok) {
                    throw new Error("No se pudieron cargar los lotes.");
                }

                const datos = await respuesta.json();
                if (solicitud !== solicitudLotes) {
                    return;
                }
                actualizarOpciones(
                    lote,
                    datos.results,
                    datos.results.length
                        ? "Selecciona un lote"
                        : "No hay lotes activos",
                    loteId,
                );
                mostrarError("");
                actualizarResumen();
            } catch {
                if (solicitud !== solicitudLotes) {
                    return;
                }
                actualizarOpciones(lote, [], "Error al cargar lotes", "");
                mostrarError("No se pudieron cargar los lotes. Intenta de nuevo.");
            }
        }

        predio.addEventListener("change", function () {
            cargarSectores(predio.value, "");
            actualizarResumen();
        });
        sector.addEventListener("change", function () {
            cargarLotes(sector.value, "");
            actualizarResumen();
        });
        [lote, formulario.querySelector("#id_cultivo"),
            formulario.querySelector("#id_unidad_medida"),
            formulario.querySelector("#id_fecha_siembra"),
            formulario.querySelector("#id_cantidad_sembrada")].forEach(
            function (campo) {
                campo.addEventListener("change", actualizarResumen);
                campo.addEventListener("input", actualizarResumen);
            },
        );

        lote.dataset.selected = lote.value;
        cargarSectores(predio.value, sector.value);
        actualizarResumen();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", inicializarRegistroSiembra);
    } else {
        inicializarRegistroSiembra();
    }
})();
