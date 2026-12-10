# ViajeAventura
## Programación Orientada a Objetos y Seguridad

### Descripción del proyecto

ViajeAventura es una aplicación desarrollada en Python que permite gestionar destinos turísticos, paquetes de viaje, salidas, reservas y el seguimiento de pasajeros.

El proyecto aplica los principios de la Programación Orientada a Objetos (POO), incorporando medidas de seguridad para proteger la información y mantener el código organizado.

### Objetivo general

Desarrollar un sistema de gestión de viajes aplicando los fundamentos de la programación orientada a objetos y buenas prácticas de seguridad, permitiendo organizar la información y administrar las reservas de manera eficiente.

### Tecnologías utilizadas

- Python.
- Programación Orientada a Objetos (POO).
- SQLite / MySQL, según configuración.
- Git y GitHub.
- Variables de entorno mediante `.env`.

### Características principales

- Registro e inicio de sesión de usuarios.
- Autenticación diferenciada para administrador y cliente.
- Gestión de destinos turísticos.
- Creación y consulta de paquetes de viaje.
- Programación de salidas con fechas, precios y capacidad.
- Registro y consulta de reservas.
- Validación de disponibilidad y cupos.
- Registro de pasajeros asociados a las reservas.
- Seguimiento del progreso de cada pasajero en las paradas del itinerario.
- Almacenamiento del historial de cambios de estado de los pasajeros.
- Organización modular del código mediante clases, servicios y DAO.
- Protección de contraseñas y validación de entradas.

### Organización del proyecto

```text
ViajeAventura/
│
├── main.py
├── .env
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
│
└── src/
    ├── negocio/
    ├── persistencia/
    ├── presentacion/
    ├── seguridad/
    └── ViajeAventura.DB
```

**Descripción de las carpetas:**

- `negocio`: contiene los modelos y servicios del sistema.
- `persistencia`: administra la conexión con la base de datos y las operaciones DAO.
- `presentacion`: contiene los menús e interfaces de consola.
- `seguridad`: contiene herramientas para proteger contraseñas y validar entradas.

### Instalación y ejecución

**1. Clonar el repositorio**

```bash
git clone https://github.com/johanra-00/ViajeAventura.git
```

**2. Ingresar a la carpeta**

```bash
cd ViajeAventura
```

**3. Abrir el proyecto en Visual Studio Code**

```bash
code .
```

**4. Instalar las dependencias**

```bash
pip install -r requirements.txt
```

**5. Configurar las variables de entorno**

Revisar el archivo `.env.example` y configurar las variables necesarias en el archivo `.env`, según el motor de base de datos que se utilizará.

**6. Ejecutar el programa**

```bash
python main.py
```

### Credenciales de acceso para pruebas

**Administrador**
- Correo: `gerencia@viajesaventura.cl`
- RUT: `76.543.210-3`
- Contraseña: `Aventura2026`

**Cliente de prueba**
- Nombre: Carlos Prueba
- Correo: `carlos.prueba2@test.cl`
- RUT: `12.345.678-5`
- Contraseña: `Viaje2027`

### Pruebas realizadas

Se realizaron pruebas funcionales para comprobar:

- Inicio de sesión de administrador y cliente.
- Creación y consulta de paquetes.
- Programación y consulta de salidas.
- Registro de reservas.
- Validación de disponibilidad de cupos.
- Consulta de reservas y pasajeros.
- Actualización del progreso de cada pasajero.
- Visualización del progreso desde el perfil del cliente.
- Registro del historial de cambios de estado.

### Seguridad

El proyecto incorpora mecanismos de protección como:

- Hash de contraseñas.
- Validación y sanitización de entradas.
- Separación de permisos según el tipo de usuario.
- Configuración mediante variables de entorno.

### Repositorio

GitHub: https://github.com/johanra-00/ViajeAventura.git