from django.contrib import admin
from .models import Post, Reply


admin.site.register(Reply)
admin.site.register(Post)

class ReportAdmin(admin.ModelAdmin):
    list_display = ('reporter', 'reported_user', 'created_at')
    search_fields = ('reporter__username', 'reported_user__username', 'reason')

# Register your models here.
