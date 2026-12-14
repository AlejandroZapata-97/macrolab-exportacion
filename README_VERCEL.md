# Vercel y PostgreSQL para Macrolab Exportaciones

La aplicación Flask puede publicarse directamente en Vercel. La persistencia se realiza en PostgreSQL conectado desde Vercel Marketplace; el catálogo y los documentos de empaque se guardan en la base, no en el sistema de archivos temporal de la Function.

## Conectar Vercel y crear la base

1. Entra a [Vercel](https://vercel.com/new) y crea un proyecto importando el repositorio `AlejandroZapata-97/macrolab-exportacion`.
2. Acepta el directorio raíz del repositorio. Vercel reconoce el `app.py` de Flask y `requirements.txt`; no hace falta comando de inicio ni `vercel.json`.
3. Desde el Dashboard de Vercel, abre **Integrations → Browse Marketplace**, instala la integración **Neon** y conéctala con este proyecto. Elige la región y el plan que prefieras; hay opciones que empiezan en $0.
4. Comprueba que Neon haya agregado `DATABASE_URL` al entorno **Production** del proyecto. La app utiliza esa variable para conectar PostgreSQL.
5. En **Settings → Environment Variables**, define `APP_PASSWORD` con una clave larga y aleatoria para Production. Si también usarás Preview, añade una clave separada a ese entorno.
6. Redeploya el proyecto para aplicar la conexión y la clave. Después abre la URL asignada por Vercel e ingresa la clave cuando el navegador la solicite.

Vercel sirve aplicaciones Flask mediante Python Functions y detecta automáticamente la instancia WSGI llamada `app` en `app.py`. Vercel Postgres como producto nativo ya no está disponible para nuevos proyectos; las bases PostgreSQL se conectan desde Marketplace, por ejemplo con Neon. [Flask en Vercel](https://vercel.com/docs/frameworks/backend/flask), [Postgres en Vercel](https://vercel.com/docs/postgres), [integración Neon](https://vercel.com/marketplace/neon)

## Qué se guarda

- Referencias: SKU, nombre, unidades por caja, peso neto y tara. Se puede crear una referencia o editar una existente desde **Registros de Catálogo**.
- Documentos de empaque: factura, fecha, cliente, teléfono, dirección, código postal, ciudad/país y sus líneas de producto con lote, orden, vencimiento, palet, cantidad, medidas y peso extra.

Las tablas se crean automáticamente cuando arranca la aplicación conectada a `DATABASE_URL`. El catálogo nuevo carga las 32 referencias de `catalogo.json`. Los documentos se crean, se actualizan y se abren desde los controles de **Datos del Documento**.

## Consideraciones

- Las variables `DATABASE_URL` y `APP_PASSWORD` son secretos del proyecto. No las incluyas en GitHub.
- Los datos que ya existieran en una base distinta, por ejemplo Render, no se copian automáticamente a Neon. Este despliegue crea una base nueva con el catálogo inicial; si ya tienes referencias reales guardadas, migra esos datos antes de usar Vercel como fuente principal.
- Neon es el proveedor PostgreSQL de Marketplace y gestiona la facturación del plan elegido a través de Vercel. Revisa el precio y los límites del plan en el paso de instalación.
- El acceso usa una clave compartida. Cualquier persona que conozca la clave puede editar el catálogo y los documentos.
