from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Password Analyzer Admin"
admin.site.site_title = "Password Analyzer"
admin.site.index_title = "Administration"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("analyzer.urls")),
]
