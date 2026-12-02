# PIBE — plataforma de bienestar estudiantil

Aplicación académica desarrollada desde el informe **Desarrollo de Implementación del Proyecto PIBE**. Incluye una interfaz React, API Django REST Framework y modelos relacionales preparados para PostgreSQL en Supabase. La arquitectura permite integrar más adelante la API con una intranet institucional, sujeto a autorización y definición de identidad institucional.

## Estado y alcance

- Sitio adaptable con inicio de sesión propio de PIBE, registro con verificación de correo y permisos por rol.
- Recursos estudiantiles, foro con alias y moderación, agenda de orientación, reservas y registro de asistencia.
- Panel DAE con métricas agregadas y exportación CSV. No muestra resultados individuales de bienestar.
- El autodiagnóstico permanece deshabilitado hasta que la institución valide el instrumento, los rangos y los mensajes de orientación.
- Las reservas no se relacionan con resultados de bienestar. Los cambios de hora requieren al menos 24 horas de anticipación.
- Este proyecto no usa SSO INACAP, no accede a sistemas internos y no está desplegado como servicio institucional.

## Requisitos

- Node.js 20.19 o posterior.
- Python 3.12 recomendado.

## Ejecución local

En una terminal desde la carpeta raíz:

```powershell
npm install
Copy-Item backend/.env.example backend/.env
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements.txt
backend/.venv/Scripts/python backend/manage.py migrate
backend/.venv/Scripts/python backend/manage.py seed_demo
backend/.venv/Scripts/python backend/manage.py create_demo_orientador
```

El comando `seed_demo` crea cuentas y contenido ficticio únicamente en modo de desarrollo. Muestra en la terminal las credenciales temporales de estudiante y administración DAE. `create_demo_orientador` crea una cuenta local independiente para el profesional, con horarios ficticios asignados; muestra la contraseña temporal solo al crearla. Esta cuenta accede a la agenda de orientación y puede registrar citas atendidas o inasistencias. En despliegues, las cuentas reales de profesionales se aprovisionan de forma controlada desde Django Admin; no existe registro público para ese rol.

Inicia la API en una terminal:

```powershell
backend/.venv/Scripts/python backend/manage.py runserver 0.0.0.0:8000
```

En otra terminal inicia la interfaz:

```powershell
npm run dev
```

Vite sirve la página local y reenvía `/api` a Django. La base SQLite local se crea dentro de `backend/`; el modo local usa el backend de correo de consola, que imprime los enlaces de verificación en la terminal de Django.

Para una demo local, usa solo las cuentas y publicaciones ficticias creadas por `seed_demo` y `create_demo_orientador`. No ingreses datos de estudiantes ni respuestas reales de bienestar. El autodiagnóstico permanece deshabilitado.

## Pruebas y compilación

Desde la raíz del proyecto, ejecuta:

```powershell
npm test
npm run build
backend/.venv/Scripts/python backend/manage.py test
```

La primera suite comprueba que cada pantalla utilizada por la aplicación tenga un componente declarado o importado. La suite Django cubre reserva, horario duplicado, límite de cancelación y el estado deshabilitado del instrumento.

## Supabase y despliegue

Se creó un proyecto Supabase exclusivo para PIBE en la organización autorizada, región São Paulo (`sa-east-1`): [abrir proyecto PIBE](https://supabase.com/dashboard/project/xutbdcndpiyvhhjxbsyu). Su referencia es `xutbdcndpiyvhhjxbsyu`. La base recién creada no contiene todavía tablas.

La API lee `DATABASE_URL`. Para enlazar PostgreSQL, copia **la cadena Session pooler** desde el botón **Connect** del proyecto y guárdala en `backend/.env` como secreto local, o en la variable secreta del servicio backend. No la incluyas en Git, el frontend ni documentación pública. El backend Render es persistente; Supabase recomienda Session pooler para clientes persistentes en redes IPv4 y conexión SSL. Consulta la [guía oficial de conexión de Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres). Al ejecutar `python manage.py migrate` con esa variable configurada, Django crea las tablas y activa Row Level Security en las tablas gestionadas por la aplicación. Django usa la conexión privada del backend; no se expone la contraseña ni la clave `service_role` al sitio.

Pasos de configuración:

1. Despliega la API con `render.yaml` y define en Render las variables marcadas como `sync: false`: `DATABASE_URL`, dominios permitidos, dominios/orígenes del frontend, correo SMTP y host permitido.
2. Cambia `PIBE_ALLOWED_EMAIL_DOMAINS` al dominio estudiantil que autorice la institución. El valor local `pibe.local` solo sirve para la demostración.
3. `DJANGO_DEBUG=false` exige `DJANGO_SECRET_KEY` y `DATABASE_URL`. En producción, usa `PIBE_COOKIE_SAMESITE=None` para cookies de sesión entre el dominio de Vercel y el de Render, HTTPS y orígenes CORS/CSRF exactos.
4. Despliega el frontend en Vercel y configura `VITE_API_URL` con la URL pública de la API, incluyendo la ruta `/api` (por ejemplo, `https://tu-api.onrender.com/api`). Dejarla vacía solo funciona en desarrollo local con el proxy de Vite; Vercel no configura ese proxy automáticamente. El frontend nunca debe contener la cadena de base de datos ni credenciales SMTP.
5. Configura un proveedor SMTP antes de permitir registro y reservas reales. Para recordatorios, agenda en el servicio backend la ejecución periódica de `python manage.py send_reminders` (por ejemplo, cada hora).
6. Crea usuarios de personal de forma controlada desde Django Admin y asigna únicamente el rol autorizado. No habilites registro público de orientadores o administradores.

`render.yaml` define el proceso web y ejecuta migraciones durante la compilación. `vercel.json` define la salida estática del frontend. La disponibilidad y condiciones de los planes de alojamiento deben confirmarse con las cuentas de despliegue que se usarán.

## Preparación para una futura intranet

La autenticación actual es independiente y usa correo/contraseña, sesiones seguras y verificación de correo. Una integración institucional posterior deberá acordar con INACAP identidad (SSO/OIDC/SAML), dominios, APIs, protección de datos, perfiles responsables, operación y revisión de seguridad. PIBE no accede directamente a bases de datos institucionales; la futura conexión debe realizarse mediante interfaces autorizadas.

## Cuidado y validación del instrumento

PIBE no entrega diagnóstico ni atención de emergencia. `PIBE_ENABLE_MOOD_INSTRUMENT` está desactivado por defecto. Para publicar un instrumento se requiere aprobación registrada con referencia, persona responsable y fecha; la institución también debe validar preguntas, interpretación, mensajes, retención y flujo de apoyo antes de activarlo. No uses información real de salud en los datos de demostración.

La interfaz incluye información de apoyo en Chile: línea *4141 y Salud Responde, conforme a sus canales oficiales. Ante una emergencia, PIBE no reemplaza servicios de salud ni protocolos institucionales.
