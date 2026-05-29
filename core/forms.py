from django import forms

from .models import Album, Artista, Cancion, Disquera, Playlist, Usuario


# Clase base usada para mantener el estilo Bootstrap en todos los formularios.
BOOTSTRAP_CLASS = "form-control"


def style_fields(form):
    for field in form.fields.values():
        existing = field.widget.attrs.get("class", "")
        field.widget.attrs["class"] = f"{existing} {BOOTSTRAP_CLASS}".strip()
    return form


# Formularios de autenticacion y registro.
class LoginForm(forms.Form):
    email = forms.EmailField(label="Correo electrónico")
    password = forms.CharField(label="Contraseña", widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)


class RegistroForm(forms.ModelForm):
    contrasena = forms.CharField(label="Contraseña", widget=forms.PasswordInput)
    confirmar_contrasena = forms.CharField(label="Confirmar contraseña", widget=forms.PasswordInput)
    tipousuario = forms.ChoiceField(
        label="Tipo de usuario",
        choices=(("Usuario", "Usuario"), ("Creador", "Creador")),
    )

    class Meta:
        model = Usuario
        fields = ["nombre", "email", "contrasena", "confirmar_contrasena", "tipousuario", "pais"]
        labels = {
            "tipousuario": "Tipo de usuario",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("contrasena") != cleaned_data.get("confirmar_contrasena"):
            self.add_error("confirmar_contrasena", "Las contraseñas no coinciden.")
        return cleaned_data


class PlaylistForm(forms.ModelForm):
    class Meta:
        model = Playlist
        fields = ["nombre", "privacidad"]
        widgets = {
            "privacidad": forms.Select(choices=(("Privada", "Privada"), ("Publica", "Pública"))),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)


class AlbumForm(forms.ModelForm):
    artista = forms.ModelChoiceField(label="Artista", queryset=Artista.objects.none(), required=False)

    class Meta:
        model = Album
        fields = ["nombre", "fechalanzamiento", "estado"]
        widgets = {
            "fechalanzamiento": forms.DateInput(attrs={"type": "date"}),
            "estado": forms.Select(choices=(("Activo", "Activo"), ("Inactivo", "Inactivo"))),
        }

    def __init__(self, *args, **kwargs):
        artist_queryset = kwargs.pop("artist_queryset", None)
        super().__init__(*args, **kwargs)
        if artist_queryset is not None:
            self.fields["artista"].queryset = artist_queryset
        else:
            self.fields["artista"].widget = forms.HiddenInput()
        style_fields(self)


class CancionForm(forms.ModelForm):
    class Meta:
        model = Cancion
        fields = ["titulo", "duracion", "album", "fechalanzamiento", "estado"]
        widgets = {
            "fechalanzamiento": forms.DateInput(attrs={"type": "date"}),
            "estado": forms.Select(choices=(("Activa", "Activa"), ("Inactiva", "Inactiva"))),
        }

    def __init__(self, *args, **kwargs):
        album_queryset = kwargs.pop("album_queryset", None)
        super().__init__(*args, **kwargs)
        if album_queryset is not None:
            self.fields["album"].queryset = album_queryset
        style_fields(self)


class ArtistaForm(forms.ModelForm):
    class Meta:
        model = Artista
        fields = ["nombre", "pais", "disquera", "estado"]
        widgets = {
            "estado": forms.Select(choices=(("Activo", "Activo"), ("Inactivo", "Inactivo"))),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["disquera"].queryset = Disquera.objects.all()
        self.fields["disquera"].required = False
        style_fields(self)


class AdminUserForm(forms.ModelForm):
    contrasena = forms.CharField(label="Contraseña", required=False, widget=forms.PasswordInput)

    class Meta:
        model = Usuario
        fields = ["nombre", "email", "contrasena", "tipousuario", "pais", "estado"]
        labels = {
            "tipousuario": "Tipo de usuario",
        }
        widgets = {
            "tipousuario": forms.Select(
                choices=(
                    ("Usuario", "Usuario"),
                    ("Creador", "Creador"),
                    ("Administrador", "Administrador"),
                )
            ),
            "estado": forms.Select(
                choices=(("Activo", "Activo"), ("Inactivo", "Inactivo"), ("Suspendido", "Suspendido"))
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()


# Formularios de suscripcion, pagos y acciones complementarias.
class SuscripcionForm(forms.Form):
    tipoplan = forms.ChoiceField(
        label="Plan",
        choices=(("Mensual", "Mensual"), ("Trimestral", "Trimestral"), ("Anual", "Anual")),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)


class PagoSimuladoForm(forms.Form):
    metodopago = forms.ChoiceField(
        label="Método de pago",
        choices=(("Tarjeta", "Tarjeta"), ("PayPal", "PayPal"), ("Transferencia", "Transferencia")),
    )
    estadopago = forms.ChoiceField(
        label="Resultado simulado",
        choices=(("Aprobado", "Aprobado"), ("Fallido", "Fallido"), ("Pendiente", "Pendiente")),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)


class CambiarCancionPlaylistForm(forms.Form):
    playlistnueva = forms.ModelChoiceField(label="Mover a playlist", queryset=Playlist.objects.none())
    orden = forms.IntegerField(label="Nuevo orden", min_value=1, initial=1)

    def __init__(self, *args, **kwargs):
        playlist_queryset = kwargs.pop("playlist_queryset", Playlist.objects.none())
        super().__init__(*args, **kwargs)
        self.fields["playlistnueva"].queryset = playlist_queryset
        style_fields(self)


class CalculoRegaliasForm(forms.Form):
    procedimiento = forms.ChoiceField(
        label="Procedimiento",
        choices=(
            ("transacciones.sp_CalcularRegaliasMensuales", "sp_CalcularRegaliasMensuales"),
            ("transacciones.sp_CalcularRegaliasConCursor", "sp_CalcularRegaliasConCursor"),
        ),
    )
    periodoinicio = forms.DateField(label="Periodo inicio", widget=forms.DateInput(attrs={"type": "date"}))
    periodofin = forms.DateField(label="Periodo fin", widget=forms.DateInput(attrs={"type": "date"}))
    montoporreproduccion = forms.DecimalField(
        label="Monto por reproducción",
        max_digits=10,
        decimal_places=4,
        min_value=0.0001,
        initial=0.0100,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)


class ReportePeriodoForm(forms.Form):
    fechainicio = forms.DateField(
        label="Desde",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    fechafin = forms.DateField(
        label="Hasta",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)
