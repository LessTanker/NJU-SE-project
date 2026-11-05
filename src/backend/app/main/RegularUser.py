from .User import User


class RegularUser(User):
    ROLE = "user"

    def can(self, action, target=None):
        if not self.active:
            return False
        if action in ("createItem", "createReservation", "updateProfile"):
            return True
        if action in ("editItem", "withdrawItem", "takeOffShelf"):
            return target is not None and target.seller_id == self.id
        if action in ("acceptReservation", "rejectReservation"):
            return target is not None and target.seller_id == self.id
        if action in ("cancelReservation", "confirmHandover"):
            return target is not None and self.id in (target.buyer_id, target.seller_id)
        return False
