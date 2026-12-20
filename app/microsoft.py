"""Ingreso con Microsoft (OAuth 2.0 / OpenID Connect).

1. La app envía al usuario a la página de Microsoft.   2. Microsoft verifica quién es.
3. Devuelve un token firmado.                          4. La app comprueba la firma y abre la sesión.

La app nunca ve la contraseña, y no hay otra forma de entrar. Solo necesita MS_CLIENT_ID: no usa ningún secreto.
"""
import os, secrets
from flask import Blueprint, abort, current_app, flash, redirect, request, session, url_for
from itsdangerous import URLSafeTimedSerializer
import acceso

zona = Blueprint("microsoft", __name__)
CLIENTE = os.environ.get("MS_CLIENT_ID", "")
PERSONALES = "9188040d-6c67-4c5b-b112-36a304b66dad"      # inquilino de las cuentas Outlook, Hotmail, Live y MSN
BASE = "https://login.microsoftonline.com/common"
# Opcional: identificadores de las organizaciones que pueden entrar, separados por comas. Vacío: cualquier cuenta de Microsoft
ORGANIZACIONES = {x.strip().lower() for x in os.environ.get("ORGANIZACIONES", "").split(",") if x.strip()}
_claves = None
acceso.PUBLICAS |= {"microsoft.ir", "microsoft.respuesta"}


def firmador(): return URLSafeTimedSerializer(current_app.secret_key, salt="microsoft")


@zona.get("/entrar/microsoft")
def ir():
    if not CLIENTE: abort(404)
    from urllib.parse import urlencode
    nonce = secrets.token_urlsafe(24)
    r = redirect(f"{BASE}/oauth2/v2.0/authorize?" + urlencode(dict(client_id=CLIENTE, response_type="id_token", response_mode="form_post",
        redirect_uri=url_for("microsoft.respuesta", _external=True), scope="openid profile email", nonce=nonce, state=nonce[:12], prompt="select_account")))
    # SameSite=None porque Microsoft responde con un formulario desde otro sitio
    r.set_cookie("ms_nonce", firmador().dumps(nonce), max_age=600, httponly=True, secure=True, samesite="None"); return r


def leer_token(token, nonce):
    """Comprueba firma, destinatario, vencimiento, emisor y nonce. Cualquier falla rechaza el ingreso."""
    import jwt
    global _claves
    _claves = _claves or jwt.PyJWKClient(f"{BASE}/discovery/v2.0/keys")
    d = jwt.decode(token, _claves.get_signing_key_from_jwt(token).key, algorithms=["RS256"], audience=CLIENTE, leeway=60,
                   options={"require": ["exp", "iss", "aud", "nonce", "tid", "oid"]})
    if d["iss"] != f"https://login.microsoftonline.com/{d['tid']}/v2.0" or not secrets.compare_digest(d["nonce"], nonce): raise ValueError("token")
    return d


@zona.post("/entrar/microsoft/respuesta")
def respuesta():
    if not CLIENTE: abort(404)
    try:
        nonce = firmador().loads(request.cookies.get("ms_nonce", ""), max_age=600)
        if request.form.get("state") != nonce[:12]: raise ValueError("state")
        d = leer_token(request.form.get("id_token", ""), nonce)
    except Exception as e:
        current_app.logger.warning("Ingreso con Microsoft rechazado: %s", type(e).__name__)
        flash("No se pudo ingresar con Microsoft. Intente otra vez.", "error"); return redirect(url_for("acceso.entrar"))
    b = current_app.bd(); marca = f"ms:{d['tid']}:{d['oid']}"; personal = d["tid"] == PERSONALES
    mail = (d.get("email") if personal else d.get("preferred_username") or "").strip().lower()
    u = b.una("SELECT * FROM usuarios WHERE clave = ?", marca)
    if not u and mail:
        u = b.una("SELECT * FROM usuarios WHERE correo = ?", mail)
        # Solo se confía en el correo de una cuenta personal: en otras organizaciones, su administrador podría inventarlo
        # Excepción: un asesor que el administrador dejó preparado para esta dirección. Nunca un administrador
        if u and u["clave"] == "ms:pendiente" and u["rol"] == "ASESOR":
            b.registrar = False; b.ejecutar("UPDATE usuarios SET clave = ? WHERE id = ?", marca, u["id"]); b.confirmar(); b.registrar = True
        elif u and not personal: flash("Esa cuenta no coincide con la registrada. Pida al administrador que cree su usuario otra vez.", "error"); return redirect(url_for("acceso.entrar"))
    permitida = bool(u) or bool(mail and (not ORGANIZACIONES or d["tid"].lower() in ORGANIZACIONES))
    if permitida and acceso.CLAVE_ADMIN:      # falta el segundo paso: la clave. Todavía no hay sesión ni usuario nuevo
        session.clear(); session["espera"] = [marca, (u["correo"] if u else mail)[:120], (d.get("name") or mail)[:120]]; r = redirect(url_for("acceso.clave"))
    elif permitida: u = u or acceso.registrar(b, mail, marca, d.get("name")); acceso.iniciar(u); r = redirect(acceso.casa(u))
    else: flash(f"{mail or 'Esa cuenta'} no tiene acceso. Use su cuenta de la organización del curso.", "error"); r = redirect(url_for("acceso.entrar"))
    r.delete_cookie("ms_nonce", secure=True, samesite="None"); return r
