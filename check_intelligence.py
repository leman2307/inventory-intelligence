
import json

from getpass import getpass

from intelligence import (
    generate_item_intelligence
)


token = getpass("JWT token: ")


result = generate_item_intelligence(
    token=token,
    business_id=3,
    inventory_id=3,
    target_days=7,
    lead_days=1
)


print(
    json.dumps(
        result,
        indent=2
    )
)
