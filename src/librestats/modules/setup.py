"""Scientific environment setup dialog."""

from librestats.ui.i18n import tr

import sys
from librestats import managed
from librestats.scientific_check import validate

from librestats.runtime import (
    legacy_runtime,
    platform_label,
    configuration_error,
    runtime_path,
    dependency_status,
)

from librestats.ui.common import (
    _doc,
    _make_dialog,
    _message,
)


_installation_active = False
_installation_session = None


def scientific_setup(*args):
    """Display the scientific environment status."""
    if _installation_active:
        _message(tr('Une installation est déjà en cours.', 'An installation is already in progress.'))
        return

    try:
        doc = _doc()
        status = dependency_status()

        ready = all(
            item["available"]
            for item in status.values()
        )

        target = runtime_path()
        waiting = target is not None and managed.pending(target).exists()
        legacy = legacy_runtime(target)
        calculation_error = None
        if ready:
            try:
                validate(legacy or (target if target and target.is_dir() else None))
            except Exception as exc:
                calculation_error = str(exc)
                ready = False

        can_install = (not ready and not waiting and not configuration_error()
                       and target is not None and not target.exists()
                       and sys.version_info >= (3, 10) and sys.maxsize > 2**32)

        add, peer = _make_dialog(
            doc,
            tr('LibreStats — Environnement scientifique', 'LibreStats — Scientific environment'),
            340,
            192,
        )

        add(
            "title", "FixedText",
            10, 8, 320, 14,
            Label=platform_label(),
            TextColor=0x17465C,
        )

        for i, (name, info) in enumerate(status.items()):
            y = 29 + 20 * i

            add(
                "name" + str(i), "FixedText",
                10, y, 100, 14,
                Label={"numpy": "NumPy", "scipy": "SciPy", "sklearn": "scikit-learn"}[name],
            )

            label = (
                tr('Disponible - ', 'Available - ') + str(info["version"])
                if info["available"]
                else tr('Indisponible', 'Unavailable')
            )

            add(
                "status" + str(i), "FixedText",
                115, y, 210, 14,
                Label=label,
                TextColor=(
                    0x16803C if info["available"]
                    else 0xB91C1C
                ),
            )

        check = tr("Vérification en attente", "Verification pending")
        if ready:
            check = tr("Calculs vérifiés · Ward et K-means", "Verified calculations · Ward and K-means")
        elif calculation_error is not None:
            check = tr("Échec du calcul · voir Diagnostic / À propos", "Calculation failed · see Diagnostics / About")
        add("check", "FixedText", 10, 93, 320, 14, Label=check,
            TextColor=0x16803C if ready else 0x8B430A)

        if waiting:
            message = tr("Maintenance en attente. Quittez LibreOffice, puis relancez LibreStats.",
                         "Maintenance pending. Quit LibreOffice, then start LibreStats again.")
        elif ready and legacy:
            message = tr("Bibliothèques TLStats réutilisées. Aucune installation nécessaire.",
                         "Using existing TLStats libraries. No installation required.")
        elif ready:
            message = tr('Aucune installation nécessaire.', 'No installation required.')
        elif can_install:
            message = tr("Installez les bibliothèques dans votre espace personnel.",
                         "Install the scientific libraries in your user directory.")
        elif target is not None and target.exists():
            if any("mixed runtime" in str(info.get("error")) for info in status.values()):
                message = tr("Fermez complètement LibreOffice puis redémarrez.", "Close LibreOffice completely and restart.")
            else:
                message = tr("Ouvrez « Localiser / réparer / supprimer… » pour réparer LibreStats.",
                             "Use “Locate / repair / remove…” to repair LibreStats.")
        else:
            message = tr("Installation indisponible. Vérifiez le diagnostic et Python 64 bits (3.10+).",
                         "Installation unavailable. Check diagnostics and 64-bit Python (3.10+).")
        add("summary", "FixedText", 10, 114, 320, 26, Label=message, MultiLine=True)
        if target is not None and target.is_dir():
            add("location", "FixedText", 10, 138, 320, 14, Label=tr(
                "Bibliothèques du dossier personnel LibreStats", "LibreStats user directory"),
                HelpText=str(target))

        add(
            "install", "Button",
            180, 163, 70, 18,
            Label=tr('Installer', 'Install'),
            Enabled=can_install,
            PushButtonType=1,
        )

        add(
            "close", "Button",
            255, 163, 75, 18,
            Label=tr('Fermer', 'Close'),
            PushButtonType=2,
        )

        dialog = peer()

        try:
            accepted = dialog.execute() == 1
        finally:
            dialog.dispose()

        if accepted and can_install:
            if confirm_installation(doc):
                run_installation()

    except Exception as exc:
        _message(str(exc), True)


def confirm_installation(doc, *, repair=False):
    """Request explicit consent before downloading packages."""
    add, peer = _make_dialog(
        doc, tr('LibreStats — Installation scientifique', 'LibreStats — Scientific installation'), 340, 155
    )

    lines = (
        (tr("Réparer et conserver une copie de la version actuelle ?", "Repair and keep a backup of the current version?")
         if repair else tr("Installer les bibliothèques de calcul ?", "Install the scientific libraries?")),
        tr("NumPy, SciPy et scikit-learn.", "NumPy, SciPy and scikit-learn."),
        tr('Téléchargement de pip et des bibliothèques depuis PyPI.', 'Download pip and libraries from PyPI.'),
        tr('Installation dans votre espace utilisateur uniquement.', 'Installation in your user directory only.'),
        tr('Aucune modification de LibreOffice.', 'No changes to LibreOffice itself.'),
        tr('Un redémarrage de LibreOffice sera nécessaire.', 'A LibreOffice restart will be required.'),
    )

    for i, line in enumerate(lines):
        add(
            "line" + str(i), "FixedText",
            10, 8 + 18 * i, 320, 14,
            Label=line,
        )

    add(
        "ok", "Button", 155, 128, 85, 18,
        Label=tr("J'accepte", 'I agree'), PushButtonType=1,
    )

    add(
        "cancel", "Button", 245, 128, 85, 18,
        Label=tr('Annuler', 'Cancel'), PushButtonType=2,
        DefaultButton=True,
    )

    dialog = peer()

    try:
        return dialog.execute() == 1
    finally:
        dialog.dispose()



def _program_directory():
    """Resolve the actual LibreOffice program directory via UNO."""
    import uno
    from pathlib import Path
    from librestats.context import get_context
    ctx = get_context().getComponentContext()
    service = ctx.ServiceManager.createInstanceWithContext(
        "com.sun.star.util.PathSubstitution", ctx)
    url = service.substituteVariables("$(prog)", True)
    return Path(uno.fileUrlToSystemPath(url))


def run_installation(*, repair=False):
    """Start scientific installation after explicit consent."""
    global _installation_active, _installation_session

    if _installation_active:
        return
    from queue import Empty
    from librestats.install_worker import InstallationWorker
    from librestats.ui.install_progress import InstallationProgress
    from librestats.ui.async_bridge import AsyncBridge
    from librestats.ui.install_guard import InstallationGuard

    program_dir = _program_directory()
    guard = InstallationGuard()
    window = InstallationProgress(_doc())

    translations = {
        "Checking installation prerequisites":
            tr('Vérification des prérequis', 'Checking installation prerequisites'),
        "Downloading pip":
            tr('Téléchargement de pip', 'Downloading pip'),
        "Installing scientific dependencies":
            tr('Installation des bibliothèques scientifiques', 'Installing scientific dependencies'),
        "Validating scientific dependencies":
            tr('Validation scientifique', 'Validating scientific dependencies'),
        "Activating scientific runtime":
            tr("Activation de l'environnement scientifique", 'Activating scientific runtime'),
        "Installation complete":
            tr('Installation terminée', 'Installation complete'),
    }

    def process_events():
        global _installation_active, _installation_session
        while True:
            try:
                kind, payload = worker.events.get_nowait()
            except Empty:
                return

            if kind == "progress":
                value, message = payload
                window.update(
                    value,
                    translations.get(message, message)
                )

            elif kind == "activity":
                window.activity(payload)

            elif kind in ("success", "error"):
                try:
                    bridge.close()
                    window.close()
                finally:
                    _installation_active = False
                    _installation_session = None
                    guard.close()
                _installation_result(kind, payload)
                return

    try:
        bridge = AsyncBridge(process_events)
    except Exception:
        window.close()
        raise

    worker = InstallationWorker(
        program_dir=program_dir, on_event=bridge.schedule, repair=repair
    )

    try:
        guard.start()
        window.show()
        _installation_active = True
        _installation_session = (worker, bridge, window, guard)
        worker.start(consent=True)
    except Exception:
        _installation_active = False
        _installation_session = None
        try:
            bridge.close()
            window.close()
        finally:
            guard.close()
        raise


def _installation_result(kind, payload):
    """Display the final installation result."""
    if kind == "success":
        _message(
            tr('Installation scientifique terminée.\n\n', 'Scientific installation completed.\n\n')
            + payload["validation"]
            + tr('\n\nEnvironnement :\n', '\n\nEnvironment:\n')
            + payload["target"]
            + tr('\n\nJournal :\n', '\n\nLog file:\n')
            + payload.get("log_file", "")
            + tr("\n\nFermez complètement LibreOffice (y compris le démarrage rapide), puis redémarrez-le. Ouvrez ensuite le diagnostic LibreStats.", "\n\nClose all LibreOffice processes (including Quickstarter), then restart. Then open LibreStats diagnostics.")
        )
    else:
        _message(
            tr("Échec de l'installation scientifique.\n\n", 'Scientific installation failed.\n\n')
            + str(payload)
            + tr('\n\nConsultez les journaux LibreStats.', '\n\nPlease check the LibreStats installation logs.'),
            True,
        )



def manage_runtime(*args):
    """Offer maintenance only for the current user's managed installation."""
    if _installation_active:
        _message(tr("Installation en cours.", "Installation in progress."))
        return
    try:
        target = runtime_path()
        if target is None or not target.is_dir():
            _message(tr("Aucune installation dédiée. Les bibliothèques système restent intactes.",
                        "No dedicated installation. System libraries are left untouched."))
            return
        managed.check_owned(target)
        if managed.pending(target).exists():
            _message(tr("Quittez complètement LibreOffice puis ouvrez le diagnostic LibreStats.",
                        "Quit LibreOffice completely and open LibreStats diagnostics."))
            return
        doc = _doc()
        add, peer = _make_dialog(doc, tr("LibreStats — Maintenance", "LibreStats — Maintenance"), 365, 178)
        add("title", "FixedText", 10, 8, 345, 14, Label=platform_label(), TextColor=0x17465C)
        add("path", "Edit", 10, 26, 345, 32, Text=str(target), ReadOnly=True, MultiLine=True, VScroll=True)
        add("repair", "RadioButton", 10, 65, 345, 16, State=1,
            Label=tr("Réparer et conserver une sauvegarde", "Repair and keep a backup"))
        add("remove", "RadioButton", 10, 85, 345, 16,
            Label=tr("Supprimer les bibliothèques de ce dossier", "Remove the libraries in this folder"))
        add("hint", "FixedText", 10, 110, 345, 28, MultiLine=True,
            Label=tr("Après confirmation, quittez LibreOffice, relancez Calc et ouvrez le diagnostic LibreStats pour terminer.",
                     "After confirmation, quit LibreOffice, restart Calc and open LibreStats diagnostics to finish."))
        add("next", "Button", 180, 149, 85, 18, Label=tr("Continuer", "Continue"), PushButtonType=1)
        add("cancel", "Button", 270, 149, 85, 18, Label=tr("Annuler", "Cancel"),
            PushButtonType=2, DefaultButton=True)
        dialog = peer()
        try:
            if dialog.execute() != 1:
                return
            remove = dialog.getControl("remove").getState() == 1
        finally:
            dialog.dispose()
        if not remove:
            if confirm_installation(doc, repair=True):
                run_installation(repair=True)
            return
        add, peer = _make_dialog(doc, tr("LibreStats — Suppression", "LibreStats — Removal"), 350, 123)
        add("warning", "FixedText", 10, 8, 330, 32, MultiLine=True,
            Label=tr("Supprimer définitivement les bibliothèques LibreStats de ce dossier ? Les sauvegardes et les fichiers système seront conservés.",
                     "Permanently remove LibreStats libraries in this folder? Backups and system files will be kept."))
        add("path", "Edit", 10, 43, 330, 38, Text=str(target), ReadOnly=True, MultiLine=True, VScroll=True)
        add("remove", "Button", 165, 94, 85, 18, Label=tr("Supprimer", "Remove"), PushButtonType=1)
        add("cancel", "Button", 255, 94, 85, 18, Label=tr("Annuler", "Cancel"),
            PushButtonType=2, DefaultButton=True)
        dialog = peer()
        try:
            if dialog.execute() != 1:
                return
        finally:
            dialog.dispose()
        managed.request_removal(target, consent=True)
        _message(tr("Suppression programmée. Quittez LibreOffice puis relancez Calc et ouvrez le diagnostic LibreStats.",
                    "Removal scheduled. Quit LibreOffice, restart Calc and open LibreStats diagnostics."))
    except Exception as exc:
        _message(str(exc), True)


def notebook_tab(*args):
    from librestats.ui.notebook import configure_tab
    configure_tab()


def extension_labels(*args):
    from librestats.ui.notebook import configure_tab
    configure_tab("labels")
