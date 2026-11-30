

"""Date calculation and reminder rules for ExpiryMate."""

from datetime import date




def _to_date(value):
    """Convert an ISO date string or date object into a date object."""

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError as error:
            raise ValueError("Invalid date format. Use YYYY-MM-DD.") from error


    raise ValueError("Date must be a date object or YYYY-MM-DD string.")







def left(date, today):
    """
    Calculate the number of days remaining until a package date.

    Positive number: days remaining.
    Zero: package date is today.
    Negative number: package date has passed.
    """

    package_date = _to_date(date)
    current_date = _to_date(today)

    return (package_date - current_date).days







def state(date, today, ahead=3):
    """
    Determine the reminder state of a food item.

    Returns:
        past: Package date has passed.
        today: Package date is today.
        soon: Package date is within the reminder period.
        fine: No reminder is needed.
    """


    if not isinstance(ahead, int) or isinstance(ahead, bool) or ahead < 0:
        raise ValueError("Reminder days must be a non-negative integer.")

    days = left(date, today)


    if days < 0:
        return "past"

    if days == 0:
        return "today"

    if days <= ahead:
        return "soon"


    return "fine"


