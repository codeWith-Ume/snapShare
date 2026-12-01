from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
# change
from.models import User, AllowedEmail 

# Register your models here.
@admin.register(User)
class CustomUserAdmin(UserAdmin):

    ordering = ("email",)

    list_display = (
        "email",
        "first_name",
        "is_approved",
        "is_active",
        "is_staff",
    )

    list_filter = (
        "is_approved",
        "is_active",
        "is_staff",
    )

    search_fields = ("email", "first_name")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal Info", {"fields": ("first_name",)}),
        ("Approval", {"fields": ("is_approved", "is_active", "is_email_verified")}),
        ("Permissions", {
            "fields": (
                "is_staff",
                "is_superuser",
                "groups",
                "user_permissions",
            )
        }),
        ("Important Dates", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "first_name", "password1", "password2"),
        }),
    )

    actions = ["approve_users"]

    @admin.action(description="Approve selected users")
    def approve_users(self, request, queryset):
        updated = queryset.update(is_approved=True, is_active=True)
        self.message_user(request, f"{updated} user(s) approved.")

@admin.register(AllowedEmail)
class AllowedEmailAdmin(admin.ModelAdmin):
    list_display = ("email", "name", "is_active", "added_at")
    list_filter = ("is_active",)
    search_fields = ("email", "name")