from app.data_store import DATA, get_current_time

for name, records in DATA.items():

    if isinstance(records, list):
        print(f"{name}: {len(records)} records")

    else:
        print(f"{name}: {records}")

print("\nApplication time:", get_current_time())