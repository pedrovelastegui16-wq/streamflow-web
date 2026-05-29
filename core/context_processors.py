def streamflow_session(request):
    return {
        "session_user": {
            "usuarioId": request.session.get("usuarioId"),
            "nombre": request.session.get("nombre"),
            "email": request.session.get("email"),
            "tipoUsuario": request.session.get("tipoUsuario"),
        },
        "current_role": request.session.get("tipoUsuario"),
    }
