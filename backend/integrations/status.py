from ..config import get_setting



def google_maps_status():
    return {
        "configured": bool(get_setting('GOOGLE_MAPS_API_KEY')),
        "provider": "Google Maps",
    }


def stripe_status():
    return {
        "configured": bool(get_setting('STRIPE_SECRET_KEY')),
        "provider": "Stripe",
        "mode": "demo" if not get_setting('STRIPE_SECRET_KEY') else "sandbox-ready",
    }


def pipedrive_status():
    configured = all(
        get_setting(key)
        for key in (
            "PIPEDRIVE_API_TOKEN",
            "PIPEDRIVE_API_BASE_URL",
            "PIPEDRIVE_SOURCE_LABEL_ID",
        )
    )
    return {
        "configured": bool(configured),
        "provider": "Pipedrive",
        "mode": "sandbox" if configured else "pending-configuration",
    }


def whatsapp_status():
    return {
        "configured": bool(get_setting('WHATSAPP_PHONE_NUMBER')),
        "provider": "WhatsApp Business",
    }
