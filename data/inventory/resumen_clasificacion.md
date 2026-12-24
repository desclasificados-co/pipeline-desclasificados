# Resumen de clasificación del catálogo

Generado por `scrapers/clasificar.py` a partir de `catalogo.csv`; no editar a mano.

- Documentos: **23709**; descargados: **23688**; sin año: **3168**; con año inferido del título: **352**; sin tema: **2943**.
- PDF idénticos (mismo sha256 en más de un doc_id): 8750 copias de más.
- CEV: 7272 filas repiten colección, título y fecha de otra (el archivo publica casi todo dos veces, con distinto id).
- CIA: 7844 fichas son de relevancia media (Colombia aparece en el texto, no en el título): muchas no tratan de Colombia.
- Un documento puede tener hasta 3 temas, así que las tablas por tema suman más que el total.
- Temas, agencia y tipo salen de palabras clave sobre título y colección: primera pasada, sin leer el documento.

## Por fuente

| fuente | documentos | descargados | sin año | año inferido | sin tema | % sin tema |
|---|---|---|---|---|---|---|
| cev | 14827 | 14824 | 2092 | 323 | 730 | 4.9 |
| cia | 8261 | 8243 | 1060 | 29 | 2207 | 26.7 |
| nsarchive | 621 | 621 | 16 | 0 | 6 | 1.0 |

## Por década

| década | documentos |
|---|---|
| 1940s | 454 |
| 1950s | 984 |
| 1960s | 2093 |
| 1970s | 2096 |
| 1980s | 5173 |
| 1990s | 5662 |
| 2000s | 3889 |
| 2010s | 188 |
| 2020s | 2 |
| sin fecha | 3168 |

## Por agencia

| agencia_norm | documentos |
|---|---|
| Sin identificar | 9006 |
| CIA | 8696 |
| Departamento de Estado | 3962 |
| DIA | 644 |
| Departamento de Justicia | 549 |
| Embajada en Bogotá | 227 |
| No gubernamental | 213 |
| Departamento de Defensa | 196 |
| DEA | 69 |
| Casa Blanca/NSC | 65 |
| Otra agencia de EE. UU. | 58 |
| FBI | 18 |
| Otra embajada de EE. UU. | 6 |

## Por tipo de documento

| tipo_doc_norm | documentos |
|---|---|
| sin identificar | 14937 |
| informe | 3199 |
| otro | 1550 |
| memorando | 1168 |
| boletín periódico | 1044 |
| prensa o fuente abierta | 784 |
| cable | 444 |
| estimación o informe de inteligencia | 241 |
| carta | 224 |
| guía o índice del archivo | 75 |
| documento judicial | 32 |
| correo | 11 |

## Por tema

| tema | documentos |
|---|---|
| Derechos humanos y violencia contra civiles | 3517 |
| Narcotráfico y política antidrogas | 3270 |
| (sin tema) | 2943 |
| Fuerzas militares, policía y seguridad | 2909 |
| Boletines periódicos y prensa (multitema) | 2573 |
| Relaciones Colombia–EE. UU. y diplomacia | 2268 |
| Conflicto armado por regiones de Colombia | 2223 |
| Política interna y elecciones | 2024 |
| Empresas y conflicto (Chiquita, DynCorp, Oxy) | 1982 |
| Región y fronteras (Venezuela, Perú, Ecuador, Centroamérica) | 1855 |
| Paramilitarismo | 1684 |
| Guerrillas e insurgencia | 1570 |
| Economía, petróleo y comercio | 1377 |
| Guerra Fría, comunismo, Cuba y URSS | 1089 |
| EE. UU.: gobierno, Congreso y asuntos internos de la CIA | 925 |
| Inteligencia y operaciones encubiertas | 919 |
| Terrorismo y secuestro | 593 |
| Palacio de Justicia | 280 |
| Proceso de paz | 97 |

## Década × tema

| tema | 1940s | 1950s | 1960s | 1970s | 1980s | 1990s | 2000s | 2010s | 2020s | sin fecha |
|---|---|---|---|---|---|---|---|---|---|---|
| Derechos humanos y violencia contra civiles | 2 | 0 | 100 | 314 | 678 | 1413 | 855 | 84 | 1 | 70 |
| Narcotráfico y política antidrogas | 0 | 1 | 0 | 272 | 1109 | 1146 | 523 | 21 | 0 | 198 |
| (sin tema) | 106 | 276 | 344 | 303 | 680 | 74 | 15 | 3 | 0 | 1142 |
| Fuerzas militares, policía y seguridad | 22 | 31 | 483 | 276 | 210 | 414 | 473 | 16 | 0 | 984 |
| Boletines periódicos y prensa (multitema) | 83 | 297 | 552 | 508 | 666 | 96 | 15 | 3 | 0 | 353 |
| Relaciones Colombia–EE. UU. y diplomacia | 2 | 7 | 18 | 231 | 189 | 394 | 706 | 4 | 0 | 717 |
| Conflicto armado por regiones de Colombia | 0 | 1 | 0 | 30 | 317 | 1015 | 813 | 6 | 0 | 41 |
| Política interna y elecciones | 127 | 70 | 69 | 247 | 186 | 330 | 318 | 0 | 0 | 677 |
| Empresas y conflicto (Chiquita, DynCorp, Oxy) | 0 | 1 | 4 | 4 | 95 | 1030 | 625 | 26 | 0 | 197 |
| Región y fronteras (Venezuela, Perú, Ecuador, Centroamérica) | 93 | 98 | 140 | 280 | 752 | 154 | 137 | 19 | 0 | 182 |
| Paramilitarismo | 0 | 0 | 0 | 2 | 65 | 877 | 677 | 20 | 0 | 43 |
| Guerrillas e insurgencia | 3 | 23 | 441 | 147 | 253 | 574 | 106 | 8 | 0 | 15 |
| Economía, petróleo y comercio | 21 | 96 | 90 | 142 | 542 | 97 | 263 | 2 | 0 | 124 |
| Guerra Fría, comunismo, Cuba y URSS | 78 | 159 | 320 | 110 | 273 | 14 | 2 | 0 | 0 | 133 |
| EE. UU.: gobierno, Congreso y asuntos internos de la CIA | 57 | 116 | 168 | 158 | 319 | 9 | 33 | 2 | 1 | 62 |
| Inteligencia y operaciones encubiertas | 6 | 32 | 212 | 41 | 94 | 244 | 250 | 25 | 0 | 15 |
| Terrorismo y secuestro | 1 | 0 | 8 | 49 | 266 | 174 | 77 | 3 | 0 | 15 |
| Palacio de Justicia | 0 | 0 | 0 | 0 | 182 | 89 | 2 | 7 | 0 | 0 |
| Proceso de paz | 1 | 1 | 0 | 4 | 30 | 47 | 14 | 0 | 0 | 0 |

## Por año

| año | documentos |
|---|---|
| 1941 | 3 |
| 1942 | 5 |
| 1943 | 4 |
| 1944 | 3 |
| 1945 | 5 |
| 1946 | 35 |
| 1947 | 44 |
| 1948 | 169 |
| 1949 | 186 |
| 1950 | 141 |
| 1951 | 91 |
| 1952 | 87 |
| 1953 | 102 |
| 1954 | 93 |
| 1955 | 65 |
| 1956 | 97 |
| 1957 | 97 |
| 1958 | 102 |
| 1959 | 109 |
| 1960 | 207 |
| 1961 | 174 |
| 1962 | 143 |
| 1963 | 279 |
| 1964 | 249 |
| 1965 | 362 |
| 1966 | 225 |
| 1967 | 227 |
| 1968 | 111 |
| 1969 | 116 |
| 1970 | 186 |
| 1971 | 190 |
| 1972 | 247 |
| 1973 | 152 |
| 1974 | 183 |
| 1975 | 322 |
| 1976 | 113 |
| 1977 | 378 |
| 1978 | 195 |
| 1979 | 130 |
| 1980 | 86 |
| 1981 | 228 |
| 1982 | 447 |
| 1983 | 700 |
| 1984 | 739 |
| 1985 | 727 |
| 1986 | 691 |
| 1987 | 406 |
| 1988 | 556 |
| 1989 | 593 |
| 1990 | 574 |
| 1991 | 290 |
| 1992 | 336 |
| 1993 | 487 |
| 1994 | 414 |
| 1995 | 369 |
| 1996 | 553 |
| 1997 | 1085 |
| 1998 | 796 |
| 1999 | 758 |
| 2000 | 784 |
| 2001 | 716 |
| 2002 | 618 |
| 2003 | 597 |
| 2004 | 335 |
| 2005 | 275 |
| 2006 | 142 |
| 2007 | 121 |
| 2008 | 137 |
| 2009 | 164 |
| 2010 | 60 |
| 2011 | 57 |
| 2012 | 14 |
| 2013 | 15 |
| 2014 | 10 |
| 2015 | 11 |
| 2016 | 6 |
| 2017 | 1 |
| 2018 | 12 |
| 2019 | 2 |
| 2022 | 2 |
| sin fecha | 3168 |
