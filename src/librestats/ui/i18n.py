"""Language selection for the LibreOffice interface."""

from librestats.context import get_context


def ui_language():
    """Return the supported LibreOffice interface language."""
    try:
        ctx = get_context().getComponentContext()

        provider = ctx.ServiceManager.createInstanceWithContext(
            "com.sun.star.configuration.ConfigurationProvider",
            ctx,
        )

        import uno

        argument = uno.createUnoStruct(
            "com.sun.star.beans.PropertyValue"
        )
        argument.Name = "nodepath"
        argument.Value = "/org.openoffice.Setup/L10N"

        config = provider.createInstanceWithArguments(
            "com.sun.star.configuration.ConfigurationAccess",
            (argument,),
        )

        locale = config.getPropertyValue("ooLocale")

        if str(locale).lower().startswith("fr"):
            return "fr"

    except Exception:
        pass

    return "en"


def tr(fr, en):
    """Select the French or English interface text."""
    return fr if ui_language() == "fr" else en
