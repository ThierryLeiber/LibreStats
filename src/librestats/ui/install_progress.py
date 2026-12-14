"""Scientific installation progress dialog."""

from librestats.ui.i18n import tr

from librestats.ui.common import _make_dialog


class InstallationProgress:
    """Native UNO progress dialog."""

    def __init__(self, doc):
        add, peer = _make_dialog(
            doc,
            tr('LibreStats — Installation scientifique', 'LibreStats — Scientific installation'),
            340,
            115,
            closeable=False,
        )

        add(
            "title", "FixedText",
            10, 8, 320, 14,
            Label=tr("Installation de l'environnement scientifique", 'Installing the scientific environment'),
        )

        add(
            "status", "FixedText",
            10, 30, 320, 14,
            Label=tr('Initialisation…', 'Initializing…'),
        )

        add(
            "progress", "ProgressBar",
            10, 50, 320, 15,
            ProgressValueMin=0,
            ProgressValueMax=100,
            ProgressValue=0,
        )

        add(
            "percent", "FixedText",
            10, 70, 320, 12,
            Label="0 %",
        )

        add(
            "hint", "FixedText",
            10, 90, 320, 14,
            Label=tr("Ne fermez pas LibreOffice pendant l'installation.", 'Do not close LibreOffice during installation.'),
        )

        self.dialog = peer()

    def update(self, value, message):
        """Update progress from the GUI thread only."""
        value = max(0, min(100, int(value)))

        self.dialog.getControl(
            "progress"
        ).getModel().ProgressValue = value

        self.dialog.getControl(
            "status"
        ).getModel().Label = str(message)

        self.dialog.getControl(
            "percent"
        ).getModel().Label = f"{value} %"

    def activity(self, seconds):
        """Display elapsed time, not an estimated download percentage."""
        minutes, seconds = divmod(int(seconds), 60)
        self.dialog.getControl("hint").getModel().Label = (
            tr("Installation en cours", "Installation in progress")
            + f" — {minutes:02d}:{seconds:02d} — "
            + tr("Ne pas fermer", "Do not close")
        )

    def show(self):
        self.dialog.setVisible(True)

    def close(self):
        self.dialog.dispose()
