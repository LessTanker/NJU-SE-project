from .User import User


class Admin(User):
    ROLE = "admin"

    def can(self, action, target=None):
        return self.active and action in (
            "updateProfile",
            "reviewItem",
            "removeViolation",
            "disableUser",
            "inspectUser",
            "queryAdmin",
            "cancelByAdmin",
        )
