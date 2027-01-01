from getpass import getpass
import sys

from auth_service import create_user, initialize_database


def main():
    if len(sys.argv) != 2:
        print("Usage: python create_admin.py USERNAME")
        raise SystemExit(1)

    username = sys.argv[1]
    password = getpass("Create administrator password: ")
    confirmation = getpass("Confirm password: ")

    if password != confirmation:
        print("Passwords do not match.")
        raise SystemExit(1)

    try:
        initialize_database()
        user_id = create_user(username, password)
        print(f"Administrator created successfully. User ID: {user_id}")
    except ValueError as error:
        print(f"Invalid input: {error}")
        raise SystemExit(1)
    except Exception as error:
        print(f"Could not create administrator: {error}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
