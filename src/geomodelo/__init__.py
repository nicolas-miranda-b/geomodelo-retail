"""Geomodelo de expansión: ¿dónde abro la próxima tienda, cuánto canibaliza y cuánto margen deja?

Santa Cruz de la Sierra en hexágonos H3, con la red vial real de OpenStreetMap y una
población, unas tiendas, unas ventas y un alquiler simulados con semilla fija. Un modelo de
Huff reparte la demanda entre los locales y un modelo de ventas con aprendizaje automático,
validado dejando una tienda fuera, corrige lo que la gravedad sola no explica. El margen de
contribución ordena los sitios; una regla simple y una sensibilidad con quiebres los ponen
a prueba.
"""

__version__ = "1.0.0"
