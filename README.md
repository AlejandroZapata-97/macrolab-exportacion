# Macrolab Exportaciones en Render

Aplicación web Flask con catálogo persistente en PostgreSQL y protección de acceso por clave. `render.yaml` define el servicio web y la base de datos en la misma región. El catálogo de inicio carga las 32 referencias incluidas en `catalogo.json`.

Desde **Registros de Catálogo** puedes crear referencias o seleccionar una existente para editar su descripción, unidades por caja, peso neto y tara. El SKU identifica la referencia y se mantiene fijo en la edición.

## Desplegar

1. Sube este proyecto a un repositorio privado de GitHub. No subas `.venv`, `dist`, `build`, `data` ni archivos de base de datos; `.gitignore` ya los excluye.
2. En Render, selecciona **New → Blueprint**, conecta el repositorio y aplica el Blueprint de `render.yaml`.
3. El Blueprint crea un servicio web y una base PostgreSQL privada. Esta configuración elige planes pagos para mantener la base de datos disponible sin el vencimiento de 30 días del plan gratuito. Render muestra el precio antes de confirmar la creación.
4. Espera a que el despliegue quede **Live**. En el servicio Render, abre **Environment** y consulta el valor generado para `APP_PASSWORD`.
5. Abre la URL `https://macrolab-exportaciones.onrender.com` asignada por Render. El navegador solicitará usuario y clave; el usuario puede ser cualquier texto y la clave es el valor de `APP_PASSWORD`.
6. Prueba `https://<URL-DEL-SERVICIO>/health`; debe devolver `{"status":"ok"}`.

Render despliega automáticamente los siguientes cambios que subas a la rama conectada. No subas la clave ni la URL de conexión de PostgreSQL al repositorio.

## Persistencia y acceso

Las referencias creadas desde la interfaz quedan en PostgreSQL y siguen disponibles tras reinicios y despliegues. La base solo acepta conexiones desde la red privada de Render. El acceso al sitio se protege mediante una clave compartida almacenada como variable de entorno.

La versión gratuita de Render no admite discos persistentes y su PostgreSQL gratuito expira a los 30 días; por eso no es adecuada para guardar referencias de forma permanente. Revisa el precio de los planes del Blueprint antes de confirmarlo. Mantén respaldos de la base según el plan y las políticas de tu empresa.

Si el sitio se usará como herramienta interna, ten presente que Render entrega una URL pública: compártela solo con las personas autorizadas y conserva la clave fuera del repositorio.

## Configuración manual alternativa

Si creas los recursos desde el Dashboard en vez de usar Blueprint, configura un servicio Python con:

- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:app --workers 2 --threads 4 --timeout 120`
- Health check: `/health`
- Variables: `DATABASE_URL` (conexión interna de tu Postgres) y `APP_PASSWORD` (clave larga y aleatoria)

Usa la misma región para el servicio y la base PostgreSQL.
