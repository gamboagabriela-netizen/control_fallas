from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count
from functools import wraps

from .models import Estudiante, Docente, Falta, Curso


def requiere_coordinador(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_superuser:
            messages.error(request, "Acceso denegado. Se requieren permisos de coordinador.")
            return redirect("inicio")
        return view_func(request, *args, **kwargs)
    return wrapper


def requiere_docente(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.groups.filter(name="Docentes").exists():
            messages.error(request, "Acceso denegado. Se requieren permisos de docente.")
            return redirect("inicio")
        return view_func(request, *args, **kwargs)
    return wrapper


def requiere_estudiante(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.groups.filter(name="Estudiantes").exists():
            messages.error(request, "Acceso denegado. Se requieren permisos de estudiante.")
            return redirect("inicio")
        return view_func(request, *args, **kwargs)
    return wrapper


def inicio(request):
    return render(request, "core/inicio.html")


def login(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        tipo_usuario = request.POST["tipo_usuario"]

        usuario = authenticate(request, username=username, password=password)

        if usuario is not None:
            if tipo_usuario == "Coordinador" and usuario.is_superuser:
                auth_login(request, usuario)
                return redirect("dashboard")
            elif tipo_usuario == "Docente" and usuario.groups.filter(name="Docentes").exists():
                auth_login(request, usuario)
                return redirect("dashboard")
            elif tipo_usuario == "Estudiante" and usuario.groups.filter(name="Estudiantes").exists():
                auth_login(request, usuario)
                return redirect("dashboard")
            else:
                messages.error(request, "El tipo de usuario seleccionado no corresponde con su cuenta.")
        else:
            messages.error(request, "Usuario o contraseña incorrectos.")

    return render(request, "core/login.html")


@login_required(login_url="login")
def dashboard(request):
    context = {}

    if request.user.is_superuser:
        context['tipo_usuario'] = 'Coordinador'
    elif request.user.groups.filter(name="Docentes").exists():
        context['tipo_usuario'] = 'Docente'
    elif request.user.groups.filter(name="Estudiantes").exists():
        context['tipo_usuario'] = 'Estudiante'

    return render(request, "core/dashboard.html", context)


@login_required(login_url="login")
def cursos(request):
    lista = Curso.objects.all()
    return render(request, "core/cursos.html", {"cursos": lista})


@login_required(login_url="login")
def estudiantes_por_curso(request, curso_id):
    curso = get_object_or_404(Curso, id=curso_id)
    estudiantes = Estudiante.objects.filter(curso=curso.nombre).order_by('apellido', 'nombre')
    return render(request, "core/estudiantes_por_curso.html", {
        "curso": curso,
        "estudiantes": estudiantes
    })


@requiere_coordinador
def estudiantes(request):
    lista = Estudiante.objects.all()
    return render(request, "core/estudiantes.html", {"estudiantes": lista})


@requiere_coordinador
def agregar_estudiante(request):
    if request.method == "POST":
        curso = get_object_or_404(Curso, id=request.POST["curso"])
        Estudiante.objects.create(
            codigo=request.POST["codigo"],
            nombre=request.POST["nombre"],
            apellido=request.POST["apellido"],
            curso=curso.nombre
        )
        return redirect("estudiantes")

    cursos = Curso.objects.all()
    return render(request, "core/agregar_estudiante.html", {"cursos": cursos})


@login_required(login_url="login")
def editar_estudiante(request, id):
    estudiante = get_object_or_404(Estudiante, id=id)

    if request.method == "POST":
        curso = get_object_or_404(Curso, id=request.POST["curso"])
        estudiante.codigo = request.POST["codigo"]
        estudiante.nombre = request.POST["nombre"]
        estudiante.apellido = request.POST["apellido"]
        estudiante.curso = curso.nombre
        estudiante.save()
        return redirect("estudiantes")

    cursos = Curso.objects.all()
    return render(request, "core/editar_estudiante.html", {
        "estudiante": estudiante,
        "cursos": cursos
    })


@requiere_coordinador
def eliminar_estudiante(request, id):
    estudiante = get_object_or_404(Estudiante, id=id)
    estudiante.delete()
    return redirect("estudiantes")


@requiere_coordinador
def docentes(request):
    lista = Docente.objects.all()
    return render(request, "core/docentes.html", {"docentes": lista})


@requiere_coordinador
def agregar_docente(request):
    if request.method == "POST":
        Docente.objects.create(
            codigo=request.POST["codigo"],
            nombre=request.POST["nombre"],
            apellido=request.POST["apellido"],
            materia=request.POST["materia"]
        )
        return redirect("docentes")

    return render(request, "core/agregar_docente.html")


@requiere_coordinador
def editar_docente(request, id):
    docente = get_object_or_404(Docente, id=id)

    if request.method == "POST":
        docente.codigo = request.POST["codigo"]
        docente.nombre = request.POST["nombre"]
        docente.apellido = request.POST["apellido"]
        docente.materia = request.POST["materia"]
        docente.save()
        return redirect("docentes")

    return render(request, "core/editar_docente.html", {"docente": docente})


@requiere_coordinador
def eliminar_docente(request, id):
    docente = get_object_or_404(Docente, id=id)
    docente.delete()
    return redirect("docentes")


@requiere_coordinador
def faltas(request):
    lista = Falta.objects.select_related('estudiante', 'docente').order_by('-fecha')
    return render(request, "core/faltas.html", {"faltas": lista})


@login_required(login_url="login")
def agregar_falta(request):
    if request.method == "POST":
        tipo = request.POST["tipo"]

        Falta.objects.create(
            estudiante=get_object_or_404(Estudiante, id=request.POST["estudiante"]),
            docente=get_object_or_404(Docente, id=request.POST["docente"]),
            fecha=request.POST["fecha"],
            tipo=tipo,
            hora=request.POST.get("hora", ""),
            estado="Pendiente",
            motivo=""
        )
        return redirect("faltas")

    return render(request, "core/agregar_falta.html", {
        "estudiantes": Estudiante.objects.all(),
        "docentes": Docente.objects.all(),
        "cursos": Curso.objects.all()
    })


@requiere_coordinador
def editar_falta(request, id):
    falta = get_object_or_404(Falta, id=id)

    if request.method == "POST":
        tipo = request.POST["tipo"]

        falta.estudiante = get_object_or_404(Estudiante, id=request.POST["estudiante"])
        falta.docente = get_object_or_404(Docente, id=request.POST["docente"])
        falta.fecha = request.POST["fecha"]
        falta.tipo = tipo
        falta.hora = request.POST.get("hora", "")
        falta.motivo = request.POST.get("motivo", "")
        falta.estado = request.POST["estado"]
        falta.save()
        return redirect("faltas")

    return render(request, "core/editar_falta.html", {
        "falta": falta,
        "estudiantes": Estudiante.objects.all(),
        "docentes": Docente.objects.all()
    })


@requiere_coordinador
def eliminar_falta(request, id):
    falta = get_object_or_404(Falta, id=id)
    falta.delete()
    return redirect("faltas")


@login_required(login_url="login")
def faltas_pendientes(request):
    pendientes = Falta.objects.filter(estado="Pendiente").select_related(
        'estudiante', 'docente'
    ).order_by("-fecha")
    return render(request, "core/faltas_pendientes.html", {"pendientes": pendientes})


@login_required(login_url="login")
def revisar_falta(request, id):
    falta = get_object_or_404(Falta, id=id)

    if request.method == "POST":
        accion = request.POST["accion"]
        if accion == "aprobar":
            falta.estado = "Aprobada"
        elif accion == "rechazar":
            falta.estado = "Rechazada"
        falta.save()
        return redirect("faltas_pendientes")

    return render(request, "core/revisar_falta.html", {"falta": falta})


@login_required(login_url="login")
def mi_historial(request):
    estudiante = Estudiante.objects.filter(nombre__iexact=request.user.username).first()
    if not estudiante:
        estudiante = Estudiante.objects.filter(apellido__iexact=request.user.username).first()
    if not estudiante:
        estudiante = Estudiante.objects.filter(codigo__iexact=request.user.username).first()
    if not estudiante:
        messages.warning(request, "No hay registro de estudiante asociado a tu usuario.")
        return render(request, "core/historial_estudiante.html", {
            "estudiante": None,
            "faltas": [],
            "origen": "dashboard"
        })

    faltas = Falta.objects.filter(estudiante=estudiante).select_related('docente').order_by("-fecha")
    return render(request, "core/historial_estudiante.html", {
        "estudiante": estudiante,
        "faltas": faltas,
        "origen": "dashboard"
    })


@login_required(login_url="login")
def historial_estudiante(request, id):
    estudiante = get_object_or_404(Estudiante, id=id)
    faltas = Falta.objects.filter(estudiante=estudiante).select_related('docente').order_by("-fecha")
    origen = request.GET.get("origen", "estudiantes")

    return render(request, "core/historial_estudiante.html", {
        "estudiante": estudiante,
        "faltas": faltas,
        "origen": origen
    })


@requiere_coordinador
def estadisticas(request):
    cursos = Curso.objects.all()
    return render(request, "core/estadisticas.html", {"cursos": cursos})


@login_required(login_url="login")
def estadisticas_curso(request, curso_id):
    curso = get_object_or_404(Curso, id=curso_id)

    estudiantes_curso = Estudiante.objects.filter(curso=curso.nombre)
    faltas_curso = Falta.objects.filter(estudiante__curso=curso.nombre)

    total_faltas = faltas_curso.count()
    pendientes = faltas_curso.filter(estado="Pendiente").count()
    aprobadas = faltas_curso.filter(estado="Aprobada").count()
    rechazadas = faltas_curso.filter(estado="Rechazada").count()

    estudiante_mas_faltas = (
        estudiantes_curso.annotate(total=Count("falta"))
        .order_by("-total")
        .first()
    )

    # Estadisticas adicionales
    estudiantes_sin_faltas = estudiantes_curso.annotate(total_faltas=Count("falta")).filter(total_faltas=0).count()

    # Top 3 estudiantes con mas faltas
    top_estudiantes = (
        estudiantes_curso.annotate(total=Count("falta"))
        .order_by("-total")[:3]
    )

    # Distribucion por tipo de falta (con porcentaje calculado)
    faltas_por_tipo = []
    for tipo, label in Falta.TIPO_FALTA:
        count = faltas_curso.filter(tipo=tipo).count()
        porcentaje = (count / total_faltas * 100) if total_faltas > 0 else 0
        faltas_por_tipo.append({"tipo": label, "count": count, "porcentaje": round(porcentaje, 1)})

    # Distribucion por docente
    from django.db.models import Count as DjangoCount
    faltas_por_docente = (
        faltas_curso.values('docente__nombre', 'docente__apellido')
        .annotate(count=DjangoCount('id'))
        .order_by('-count')[:5]
    )

    # Promedio de faltas por estudiante
    promedio_faltas = total_faltas / estudiantes_curso.count() if estudiantes_curso.count() > 0 else 0

    # Tasa de aprobacion
    tasa_aprobacion = (aprobadas / total_faltas * 100) if total_faltas > 0 else 0

    return render(request, "core/estadisticas_curso.html", {
        "curso": curso,
        "total_faltas": total_faltas,
        "pendientes": pendientes,
        "aprobadas": aprobadas,
        "rechazadas": rechazadas,
        "estudiante_mas_faltas": estudiante_mas_faltas,
        "estudiantes_count": estudiantes_curso.count(),
        "estudiantes_sin_faltas": estudiantes_sin_faltas,
        "top_estudiantes": top_estudiantes,
        "faltas_por_tipo": faltas_por_tipo,
        "faltas_por_docente": faltas_por_docente,
        "promedio_faltas": round(promedio_faltas, 2),
        "tasa_aprobacion": round(tasa_aprobacion, 1),
    })


@login_required(login_url="login")
def justificar_falta(request, id):
    falta = get_object_or_404(Falta, id=id)

    if request.method == "POST":
        falta.fecha_justificacion = request.POST["fecha_justificacion"]
        falta.observaciones = request.POST["observaciones"]
        falta.justificada = True

        if "documento" in request.FILES:
            falta.documento = request.FILES["documento"]

        falta.save()
        return redirect("historial_estudiante", falta.estudiante.id)

    return render(request, "core/justificar_falta.html", {"falta": falta})
