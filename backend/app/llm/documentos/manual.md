# Manual de uso del Restaurante X

## Plan del día
Muestra, para cada plato, cuántas porciones preparar ("porciones a preparar") y el rango en que se espera que caiga la venta. La cifra a preparar es la venta esperada más un margen de seguridad propio de cada plato: así se reduce el riesgo de que el plato se agote. Cada plato explica en una frase por qué cambia: lluvia, festivo, parciales, vacaciones o un evento local.

## Horizonte del pronóstico
El sistema pronostica los 7 días siguientes al último día con ventas registradas. No se puede consultar una fecha más lejana ni una pasada.

## Compras
La lista de compras multiplica las porciones a preparar de cada día por la cantidad de cada insumo que lleva una porción (la receta). Se agrupa por tipo de insumo. Si se cambia una receta en Administración, la lista de compras cambia.

## Cierre del día
Al cerrar el día se registran las porciones preparadas, vendidas y desechadas, y una nota libre (por ejemplo "se acabó el fríjol a las 2 pm" o "llovió fuerte"). Esos datos permiten medir cuánto se desperdició y alimentan el reentrenamiento del modelo.

## Indicadores
Comparan el desperdicio (porciones no vendidas), los platos agotados y el error de planeación antes y después de usar el sistema. El error se mide con WAPE, el Error Porcentual Absoluto Ponderado: mientras menor sea, mejor. Se compara siempre contra el método ingenuo (repetir la venta del mismo día de la semana anterior); si el modelo no lo supera, no aporta.

## Datos sintéticos
Mientras no haya ventas reales del restaurante, los datos son de demostración. El sistema lo avisa en el panel de inteligencia artificial. Las cifras sirven para probar el funcionamiento, no para decidir compras reales.

## Eventos locales
Un paro, una feria o un partido cambian la demanda. El administrador puede registrarlos con su fecha y su efecto (por ejemplo -30 % o +12 %), y el modelo los tiene en cuenta en esos días.

## Roles
El administrador gestiona platos, recetas, ventas, calendario, eventos y usuarios. El jefe de cocina consulta el plan, las compras y registra el cierre del día.

## Reentrenamiento
Cada noche se actualiza el clima y se recalcula la predicción de los 7 días. Cada mes se reentrena el modelo y solo se activa la versión nueva si no empeora a la actual.

## Glosario
WAPE: siglas de Weighted Absolute Percentage Error, Error Porcentual Absoluto Ponderado. Mide cuánto se equivoca la predicción en promedio, como porcentaje de lo vendido. Un WAPE de 16 % significa que la predicción se desvía un 16 % de lo realmente vendido; menor es mejor.
Método ingenuo: predecir que hoy se venderá lo mismo que el mismo día de la semana pasada. Es la vara con la que se compara el modelo.
Porciones a preparar: la venta esperada más un margen de seguridad, para que el plato no se agote.
Rango de venta: intervalo en el que se espera que caiga la venta del día (el 80 % de las veces).
Bosque aleatorio y Ridge: los dos algoritmos que compiten cada vez que se entrena; se activa el que menos se equivoca en los últimos 60 días.
Datos sintéticos: ventas inventadas para demostración, no del restaurante real.
