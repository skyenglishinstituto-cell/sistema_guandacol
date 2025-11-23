Sistema Digital de Gestión - Delegación Guandacol (versión mejorada)

Contenido:
- app.py : aplicación principal (Flask)
- models.py : modelos de datos
- templates/ : vistas Jinja2
- static/css/estilos.css : estilos básicos
- uploads/ : carpeta para archivos subidos
- instance/guandacol.db : base de datos SQLite (se crea al iniciar)
- docs/tesis_guandacol.docx : copia de tu trabajo

Usuario por defecto:
email: admin@guandacol.local
contraseña: admin123
(Por seguridad, cambiala en el primer inicio)

Instrucciones rápidas:
1) Crear y activar entorno virtual (recomendado)
2) Instalar dependencias: pip install -r requirements.txt
3) Ejecutar: python app.py
4) Acceder: http://127.0.0.1:5000

Nota: Para producción migrar a PostgreSQL/MySQL, usar HTTPS y configurar SECRET_KEY.
