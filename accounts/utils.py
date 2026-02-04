def tiene_rol(user, rol):
    return user.is_authenticated and user.groups.filter(name=rol).exists()

def es_estudiante(user):
    return tiene_rol(user, 'Estudiante')

def es_administrativo(user):
    return tiene_rol(user, 'Administrativo')

def es_nombramiento(user):
    return tiene_rol(user, 'Nombramiento')

def es_admin_sistema(user):
    return tiene_rol(user, 'admin') or user.is_superuser