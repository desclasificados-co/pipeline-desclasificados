# Investigaciones

Tres informes de diciembre de 2026 que sustentan las decisiones del pipeline. Cada uno marca qué quedó verificado contra la fuente primaria y qué no.

| Informe | Pregunta | Para qué sirve |
|---|---|---|
| [fuentes-nuevas.md](fuentes-nuevas.md) | ¿De dónde más se pueden traer desclasificados sobre Colombia y cómo lo hacen proyectos parecidos? | Priorizar fuentes; trae la receta de descarga de cada una y las decisiones que no son técnicas (material filtrado, licencias, datos personales). |
| [ocr-tecnicas.md](ocr-tecnicas.md) | ¿Cómo mejorar la calidad del OCR sobre este material? | Hoja de ruta de técnicas, con lo que se descartó. |
| [ocr-otros-archivos.md](ocr-otros-archivos.md) | ¿Cómo resolvieron otros archivos el OCR, las censuras y el control de calidad? | Diseño del patrón de oro, detección de censuras y verificación con personas. |

Notas para leerlos:
- Las rutas que empiezan por `exp/` o `scripts/` son de la carpeta de experimentos de OCR, que todavía no está en este repositorio.
- Varias recomendaciones de `fuentes-nuevas.md` ya están hechas: la descarga de la CIA desde Internet Archive y los cables del Departamento de Estado de 1973 a 1979.
- Las cifras de OCR de `ocr-tecnicas.md` salen de un patrón de oro pequeño, de una sola colección. Pruebas posteriores con documentos de otras colecciones mostraron que las marcas de duda por confianza del modelo y la detección de censuras por reglas de imagen no generalizan; lo que sí se sostuvo fue la resolución alta, la relectura de márgenes y la guarda contra bucles.
