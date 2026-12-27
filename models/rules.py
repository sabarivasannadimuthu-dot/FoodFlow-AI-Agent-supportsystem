"""One source of truth for business rules. Code AND policy PDFs read these values."""
FREE_CANCEL_STATUS = "PLACED"          # full refund
PARTIAL_CANCEL_STATUS = "PREPARING"    # partial refund
PARTIAL_CANCEL_PERCENT = 50
DELAY_MINOR_MIN = 20                   # delivery fee refunded above this
DELAY_MAJOR_MIN = 45                   # fee + % of items above this
DELAY_MAJOR_ITEM_PERCENT = 25
ITEM_REPORT_HOURS = 24                 # missing / wrong item
DAMAGE_REPORT_HOURS = 2                # damaged or quality, photo needed
HIGH_VALUE_REVIEW = 500
PAYOUT_DISPUTE_DAYS = 7
PAYOUT_REVIEW_DAYS = 3
COMPLAINT_ACK_HOURS = 4
COMPLAINT_RESOLVE_DAYS = 3
TICKET_RETENTION_YEARS = 2
LOCATION_RETENTION_DAYS = 90
