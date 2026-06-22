"""
Subsistema KYC — Verificación de Identidad e Integridad Forense.

Convierte a un visitante 'desconocido' en 'cliente verificado' leyendo su cédula
y una selfie con liveness, vía un proveedor certificado. Cada verificación emite
un Certificado de Integridad (hash encadenado, inmutable y auditable por la CMF).

Principios:
  - Provider-agnóstico: patrón Adapter (providers.py). Cambiar de proveedor = un
    archivo, sin tocar el servicio.
  - Minimización de datos (Ley 21.719): NUNCA almacenamos la selfie ni la imagen
    del documento. Eso lo retiene el proveedor certificado (encargado de datos).
    Nosotros guardamos solo el resultado, los scores y el hash del certificado.
  - Sin callejón sin salida: si el proveedor falla o queda inconcluso, se escala
    al agente humano automáticamente (service.py).
"""
