from django.conf import settings


def enlaces(request):
    return {"blog_url": settings.BLOG_URL}
