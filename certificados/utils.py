import secrets
from .models import CertificadoVotacion

def generar_codigo_5() -> str:
    # 00000 a 99999, pero lo formateamos a 5 dígitos con ceros a la izquierda
    return f"{secrets.randbelow(100000):05d}"

def generar_codigo_unico() -> str:
    while True:
        codigo = generar_codigo_5()
        if not CertificadoVotacion.objects.filter(codigo=codigo).exists():
            return codigo