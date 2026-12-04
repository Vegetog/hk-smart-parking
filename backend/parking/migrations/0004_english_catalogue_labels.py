"""Translate stored display text in place, keeping vehicle IDs and booking history."""

from django.db import migrations

# Keys reproduce the exact Unicode values written by earlier versions.
VARIANTS = {
    "\u9999\u6e2f Diesel public light bus - automatic": "Hong Kong diesel public light bus, automatic",
    "Tourismo M/2 \u539f\u5ee0\u6b50\u6d32\u898f\u683c": "Tourismo M/2, manufacturer European specification",
    "CYH52TXZ-7S-VI-C 30\u5678\u539f\u5ee0\u8eca\u9663\uff0c\u672a\u52a0\u88dd\u8ca8\u7bb1": "CYH52TXZ-7S-VI-C 30-tonne chassis, no cargo body",
    "\u9999\u6e2f Luxury Automatic": "Hong Kong Luxury Automatic",
    "\u9999\u6e2f 2025YM PCX160": "Hong Kong 2025 model year PCX160",
    "\u9999\u6e2f Camry HEV E-CVT": "Hong Kong Camry HEV E-CVT",
    "EXZ52KZ-16S-VI-C \u62d6\u982d\uff0c\u672a\u63a5\u639b\u8eca": "EXZ52KZ-16S-VI-C tractor, no trailer",
}

MESSAGES = {
    "\u79c1\u5bb6\u8eca / \u5ba2\u8ca8\u8eca": "Private car / van",
    "\u96fb\u55ae\u8eca": "Motorcycle",
    "\u8f15\u578b\u8ca8\u8eca": "Light goods vehicle",
    "\u91cd\u578b\u8ca8\u8eca": "Heavy goods vehicle",
    "\u65c5\u904a\u5df4 / \u5df4\u58eb": "Coach / bus",
    "\u8ca8\u6ac3\u8eca": "Container vehicle",
    "\u5c0f\u5df4": "Light bus",
    "\u8be5\u65f6\u6bb5\u6ca1\u6709\u552f\u4e00\u4e14\u6709\u6548\u7684\u8d39\u7387": "No unique valid rate covers this time period.",
    "\u8bb0\u5f55\u4e0d\u5b58\u5728": "Record not found.",
    "\u8d26\u53f7\u5df2\u7ed3\u675f\u6e38\u620f": "This player has ended their game.",
    "\u5df2\u9000\u51fa\u73a9\u5bb6": "Former player",
    "\u8bf7\u5148\u767b\u5f55": "Please sign in first.",
    "\u4f1a\u8bdd\u5df2\u5931\u6548\uff0c\u8bf7\u7528\u6635\u79f0\u91cd\u65b0\u767b\u5f55": "Your session has expired. Sign in again with your nickname.",
    "\u6635\u79f0\u9700\u8981 1\u201340 \u4e2a\u5b57\u7b26": "Your nickname must contain 1–40 characters.",
    "\u6635\u79f0\u5df2\u88ab\u4f7f\u7528\uff0c\u8bf7\u9009\u62e9\u767b\u5f55": "This nickname is already in use. Choose Sign in.",
    "\u5f53\u524d\u6ca1\u6709\u53ef\u5206\u914d\u7684\u505c\u8f66\u573a\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5": "No car park is available for a new player. Please try again later.",
    "\u505c\u8f66\u573a\u5df2\u4e0d\u53ef\u7528": "This car park is no longer available.",
    "\u505c\u8f66\u573a\u5df2\u88ab\u5206\u914d\uff0c\u8bf7\u91cd\u8bd5": "This car park has just been assigned. Please try again.",
    "\u6635\u79f0\u4e0d\u5b58\u5728\uff0c\u8bf7\u5148\u6ce8\u518c": "Nickname not found. Create a player first.",
    "\u8f66\u578b\u5df2\u505c\u6b62\u9500\u552e": "This vehicle model is no longer available to buy.",
    "\u91d1\u5e01\u4e0d\u8db3": "Not enough coins.",
    "\u65e0\u6743\u64cd\u4f5c\u4ed6\u4eba\u7684\u8f66\u8f86": "You cannot operate another player’s vehicle.",
    "\u8f66\u8f86\u5df2\u56de\u6536": "This vehicle has already been recycled.",
    "\u8f66\u8f86\u6709\u5173\u8054\u505c\u8f66\u6216\u9884\u7ea6\uff0c\u4e0d\u80fd\u56de\u6536": "End this vehicle’s parking and cancel its reservations before recycling it.",
    "\u505c\u8f66\u573a\u4e0d\u53ef\u7528": "This car park is unavailable.",
    "\u505c\u8f66\u573a\u5df2\u6709\u7ecf\u8425\u8005": "This car park already has an operator.",
    "\u6700\u591a\u540c\u65f6\u7ecf\u8425 5 \u4e2a\u505c\u8f66\u573a": "You can operate up to 5 car parks.",
    "\u73a9\u5bb6\u6216\u8f66\u8f86\u5df2\u5931\u6548": "This player or vehicle is no longer active.",
    "\u4f59\u989d\u5fc5\u987b\u5927\u4e8e\u96f6": "Your balance must be positive.",
    "\u8f66\u573a\u6216\u8f66\u578b\u5df2\u4e0d\u53ef\u7528": "This car park or vehicle type is unavailable.",
    "\u4e0d\u80fd\u505c\u5230\u81ea\u5df1\u7ecf\u8425\u7684\u505c\u8f66\u573a": "You cannot park at a car park you operate.",
    "\u8f66\u8f86\u7c7b\u522b\u4e0d\u517c\u5bb9": "This vehicle type is not supported.",
    "\u8f66\u8f86\u8d85\u9ad8\u6216\u9ad8\u5ea6\u89c4\u5219\u4e0d\u660e\u786e": "The vehicle exceeds the height limit, or the limit is unknown.",
    "\u5f53\u524d\u8425\u4e1a\u65f6\u95f4\u4e0d\u660e\u786e\u6216\u672a\u8425\u4e1a": "The car park is closed or its opening hours are unknown.",
    "\u7a7a\u4f4d\u6570\u636e\u7f3a\u5931\u6216\u5df2\u8fc7\u671f": "Availability data is missing or stale.",
    "\u8f66\u8f86\u5df2\u6709\u6d3b\u52a8\u505c\u8f66": "This vehicle is already parked.",
    "\u6ca1\u6709\u53ef\u7528\u5c0f\u65f6\u8d39\u7387": "No valid hourly rate is available.",
    "\u5f53\u524d\u540d\u989d\u4e0d\u8db3": "No capacity is available now.",
    "\u8be5\u8f66\u8f86\u5df2\u6709\u9884\u7ea6\uff0c\u4e0d\u80fd\u5f00\u59cb\u65e0\u9650\u65f6\u505c\u8f66": "This vehicle has a reservation and cannot start open-ended parking.",
    "\u5f53\u524d\u5bb9\u91cf\u9700\u4fdd\u7559\u7ed9\u5df2\u63a5\u53d7\u9884\u7ea6\uff0c\u6216\u5df2\u6ee1\u4f4d": "Capacity is full or held for accepted reservations.",
    "\u505c\u8f66\u72b6\u6001\u4e0d\u5141\u8bb8\u7ed3\u7b97": "This parking session cannot be settled in its current state.",
    "\u65e0\u6743\u7ed3\u675f\u4ed6\u4eba\u7684\u505c\u8f66": "You cannot end another player’s parking.",
    "\u65f6\u95f4\u6233\u5fc5\u987b\u5305\u542b\u65f6\u533a": "Timestamps must include a time zone.",
    "\u9884\u7ea6\u5f00\u59cb\u987b\u665a 1 \u5206\u949f\u81f3 24 \u5c0f\u65f6": "Reservations must start 1 minute to 24 hours from now.",
    "\u9884\u7ea6\u65f6\u957f\u987b\u4e3a 5 \u5206\u949f\u81f3 24 \u5c0f\u65f6": "Reservation duration must be 5 minutes to 24 hours.",
    "\u5f53\u524d\u6ca1\u6709\u51c6\u786e\u53ef\u7528\u540d\u989d": "No space with an exact available count is available now.",
    "\u9884\u7ea6\u8de8\u8d8a\u672a\u8425\u4e1a\u6216\u672a\u89e3\u6790\u65f6\u6bb5": "The reservation crosses a closed period or unknown opening hours.",
    "\u8f66\u8f86\u9884\u7ea6\u65f6\u6bb5\u91cd\u53e0": "This vehicle already has an overlapping reservation.",
    "\u9884\u7ea6\u65f6\u6bb5\u5bb9\u91cf\u5df2\u6ee1": "This time slot has no remaining capacity.",
    "\u65e0\u6743\u53d6\u6d88\u4ed6\u4eba\u7684\u9884\u7ea6": "You cannot cancel another player’s reservation.",
    "\u53ea\u80fd\u5728\u9884\u7ea6\u5f00\u59cb\u524d\u53d6\u6d88": "Reservations can only be cancelled before they start.",
    "\u8c03\u5ea6\u672a\u80fd\u5728\u9884\u7ea6\u65f6\u6bb5\u5185\u5f00\u59cb": "The reservation could not start within its scheduled window.",
    "\u8bf7\u5148\u7ed3\u675f\u81ea\u5df1\u7684\u5168\u90e8\u505c\u8f66": "End all your active parking before ending the game.",
    "\u73a9\u5bb6\u4e3b\u52a8\u7ed3\u675f\u6e38\u620f": "The player ended their game.",
    "\u5199\u64cd\u4f5c\u9700\u8981 1\u2013100 \u5b57\u7b26\u7684 Idempotency-Key": "Write requests require an Idempotency-Key of 1–100 characters.",
    "\u540c\u4e00\u5e42\u7b49\u952e\u4e0d\u80fd\u7528\u4e8e\u4e0d\u540c\u8bf7\u6c42": "An idempotency key cannot be reused for a different request.",
    "\u8d44\u6e90\u72b6\u6001\u5df2\u53d1\u751f\u53d8\u5316\uff0c\u8bf7\u4f7f\u7528\u65b0\u8bf7\u6c42\u91cd\u8bd5": "The resource has changed. Please submit a new request.",
    "\u5e76\u53d1\u72b6\u6001\u6301\u7eed\u53d8\u5316\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5": "Concurrent activity prevented this action. Please try again shortly.",
    "\u4e0d\u652f\u6301\u6b64\u8bf7\u6c42\u65b9\u6cd5": "Method not allowed.",
    "\u8bf7\u6c42\u9700\u8981 JSON \u5bf9\u8c61": "The request body must be a JSON object.",
    "\u8bf7\u6c42\u5b57\u6bb5\u6216\u65f6\u95f4\u683c\u5f0f\u65e0\u6548": "Invalid request fields or timestamp format.",
    "\u670d\u52a1\u6682\u65f6\u53d1\u751f\u9519\u8bef\uff0c\u8bf7\u7a0d\u540e\u91cd\u8bd5": "The service encountered an error. Please try again later.",
    "\u8bf7\u5148\u52a0\u8f7d\u9996\u9875\u4ee5\u521d\u59cb\u5316\u4f1a\u8bdd": "Load the home page first to initialise your session.",
    "\u505c\u8f66\u573a\u4e0d\u5b58\u5728\u6216\u5df2\u4e0d\u53ef\u7528": "This car park was not found or is no longer available.",
    "\u5730\u56fe\u8fb9\u754c\u9700\u8981\u6709\u5e8f\u4e14\u6709\u6548\u7684\u7ecf\u7eac\u5ea6": "Map bounds must contain valid, ordered longitude and latitude values.",
    "\u8f66\u8f86\u9ad8\u5ea6\u4e0d\u80fd\u4e3a\u8d1f\u6570": "Vehicle height cannot be negative.",
    "\u6700\u9ad8\u8d39\u7528\u5fc5\u987b\u662f\u6709\u6548\u6570\u503c": "The maximum rate must be a valid number.",
    "\u6700\u9ad8\u8d39\u7528\u5fc5\u987b\u662f\u975e\u8d1f\u6709\u9650\u6570\u503c": "The maximum rate must be a finite, non-negative number.",
    "\u8bf7\u660e\u786e\u786e\u8ba4\u7ed3\u675f\u6e38\u620f": "Please confirm that you want to end your game.",
    "\u505c\u8f66\u573a\u4e0d\u5b58\u5728": "Car park not found.",
    "\u5237\u65b0\u6682\u65f6\u5931\u8d25\uff0c\u5df2\u4fdd\u7559\u4e0a\u6b21\u6570\u636e": "Refresh failed. The previous data has been retained.",
}


def translate_labels(apps, schema_editor):
    alias = schema_editor.connection.alias
    vehicles = apps.get_model("parking", "VehicleModel").objects.using(alias)
    reservations = apps.get_model("parking", "Reservation").objects.using(alias)
    for previous, english in VARIANTS.items():
        vehicles.filter(variant=previous).update(variant=english)
    for previous, english in MESSAGES.items():
        reservations.filter(failure_reason=previous).update(failure_reason=english)


class Migration(migrations.Migration):
    dependencies = [("parking", "0003_english_display_data")]
    operations = [migrations.RunPython(translate_labels, migrations.RunPython.noop)]
