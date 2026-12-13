# Frontend: predicción de la demanda de platos (Restaurante X)

Interfaz web del sistema descrito en el FPI-07 y en el documento maestro (Sistemas Inteligentes, Grupo B, Universidad de Pamplona).

**Todos los datos son de demostración.** El backend (API con FastAPI y PostgreSQL) y el modelo de predicción todavía no existen. Los datos de ejemplo están en `src/data/demo.js`; para conectar la API basta con reemplazar las funciones de ese archivo manteniendo sus nombres.

## Cómo ejecutarlo

Requiere Node.js y pnpm.

```bash
pnpm install
pnpm dev
```

Abre la dirección que muestra la terminal (por defecto http://localhost:5173).

Para generar la versión de producción, que queda en `dist/`: `pnpm build`. Para verla: `pnpm preview`.

## Pantallas

| Pantalla | Qué hace | Caso de uso |
|---|---|---|
| Plan del día | Porciones sugeridas por plato, rango esperado, razones (día, festivo, periodo académico, lluvia, eventos) y ajuste manual con motivo | CU-03 |
| Compras | Lista de insumos para 1 a 7 días según el plan y las recetas; exportar a CSV e imprimir | RF-08 |
| Cierre del día | Porciones preparadas, vendidas, desechadas y platos agotados; calcula el desperdicio y el error | CU-04 |
| Indicadores | Calendarios de desperdicio (línea base frente a piloto), comparación antes y después, y comparación de modelos | RF-10 |
| Administración | Platos, recetas, carga de ventas (CSV), calendario académico, eventos y usuarios | CU-01, RF-01, RF-02 |

El selector de rol de la cabecera muestra la vista del administrador o la del jefe de cocina. Los ajustes, cierres y compras marcadas se guardan en el navegador.

## Estructura

- `src/data/demo.js`: datos y modelo de demostración (festivos de Colombia, calendario académico de ejemplo, clima, platos, recetas e historia).
- `src/lib/plan.js`: plan del día (predicción + ajuste) y lista de compras.
- `src/store.js`: estado compartido de la interfaz.
- `src/views/`: las cinco pantallas.
- `src/components/`: tira semanal, clima, razones y componentes de cada pantalla.
- `src/styles/`: fuentes, tokens de diseño (mundo visual: calendario de pared) y estilos base.
