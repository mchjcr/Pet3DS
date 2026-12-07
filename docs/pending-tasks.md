# Tareas posteriores a la validación del actualizador

Estas tareas quedan pendientes hasta confirmar en la consola que la comprobación
y la instalación de actualizaciones funcionan. No iniciarlas durante las pruebas
actuales del actualizador.

**Prerrequisito cumplido:** el usuario confirmó la instalación y el reinicio del
CIA, y después la actualización y reapertura del 3DSX en su consola. Las tareas
de investigación siguientes ya pueden comenzar. La confirmación del usuario
sigue siendo obligatoria antes de modificar la opción de parcheo de Luma.

- [x] **Parche de aplicaciones de Luma:** investigar cómo detectar si está
  habilitada la opción «Enable game patching» y cómo activarla si está deshabilitada.
  Antes de cambiarla, explicar al usuario qué se modificará y solicitar su
  confirmación explícita. Verificar compatibilidad con la configuración y las
  versiones de Luma utilizadas.
- [x] **Aplicar cambios sin reiniciar la consola:** revisar el código de Anemone
  para determinar cómo actualiza HOME Menu después de cambiar un tema. Comprobar
  si reinicia el proceso, solicita una recarga u otra operación, y evaluar si ese
  mecanismo puede servir para visualizar los cambios de Pet3DS sin reiniciar la
  consola. No asumir el mecanismo ni su compatibilidad antes de investigarlo.

Solicitud del usuario registrada el 6 de diciembre de 2026.

Implementación preparada en v1.0.7-dev: confirmación y copia de configuración de
Luma, y recarga de HOME mediante la notificación `0x202` usada por Anemone. La
configuración leída por FTP identifica Luma 13.5 / formato 3.16 con el parcheo
ya activado. Ambas tareas siguen pendientes de validación en consola; no se
modificó la configuración de Luma de esta consola durante la preparación.

Estado de publicación v1.0.8: ambas investigaciones e implementaciones completadas.
La recarga de mascotas con el motor v2 fue confirmada por el usuario en CIA.
Las pruebas específicas con el parcheo de Luma desactivado y de interrupciones
se mantienen como ampliación de cobertura, sin cambiar la configuración ya
activada de su consola.
