from garminconnect import Garmin, Path
import os
import sys
import dotenv
from getpass import getpass
from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)
from dataclasses import dataclass
from datetime import datetime, timedelta
import requests

dotenv.load_dotenv()
def get_mfa() -> str:
    """Get MFA token."""
    return input("MFA one-time code: ")

@dataclass
class Config:
    # Load environment variables
    email = os.getenv("GARMIN_EMAIL") or os.getenv("EMAIL")
    password = os.getenv("GARMIN_PASSWORD") or os.getenv("PASSWORD")
    tokenstore = os.path.expanduser("~/.garminconnect")

    # Date settings
    today = datetime.today()
    week_start = today - timedelta(days=7)
    month_start = today - timedelta(days=30)
    # API call settings
    default_limit = 100
    start = 0
    start_badge = 1  # Badge related calls start counting at 1

    # Activity settings
    activitytype = ""  # Possible values: cycling, running, swimming, multi_sport, fitness_equipment, hiking, walking, other
    activityfile = "test_data/*.gpx"  # Supported file types: .fit .gpx .tcx
    workoutfile = "test_data/sample_workout.json"  # Sample workout JSON file

    # Export settings
    export_dir = Path("your_data")
    export_dir.mkdir(exist_ok=True)


def init_api(config:Config) -> Garmin | None:
    """Initialize Garmin API with smart error handling and recovery."""
    # First try to login with stored tokens
    try:
        print(f"Attempting to login using stored tokens from: {config.tokenstore}")

        garmin = Garmin()
        garmin.login(config.tokenstore)
        print("Successfully logged in using stored tokens!")
        return garmin

    except GarminConnectTooManyRequestsError as err:
        print(f"\n❌ {err}")
        sys.exit(1)

    except (
        FileNotFoundError,
        GarminConnectAuthenticationError,
        GarminConnectConnectionError,
    ):
        print("No valid tokens found. Requesting fresh login credentials.")

    # Loop for credential entry with retry on auth failure
    while True:
        # Get credentials if not provided
        if not config.email or not config.password:
            config.email = input("Email address: ").strip()
            config.password = getpass("Password: ")

        print("Logging in with credentials...")
        garmin = Garmin(
            email=config.email, password=config.password, is_cn=False, return_on_mfa=True
        )
        result1, result2 = garmin.login()

        if result1 == "needs_mfa":
            print("Multi-factor authentication required")

            mfa_code = get_mfa()
            print("🔄 Submitting MFA code...")

            try:
                garmin.resume_login(result2, mfa_code)
                print("✅ MFA authentication successful!")

            except GarminConnectTooManyRequestsError:
                print("❌ Too many MFA attempts")
                print("💡 Please wait 30 minutes before trying again")
                sys.exit(1)
            except GarminConnectAuthenticationError as mfa_error:
                # Handle specific errors from MFA
                error_str = str(mfa_error)
                print(f"🔍 Debug: MFA error details: {error_str}")
                if "401" in error_str or "403" in error_str:
                    print("❌ Invalid MFA code")
                    print("💡 Please verify your MFA code and try again")
                    continue
                # Other HTTP errors - don't retry
                print(f"❌ MFA authentication failed: {mfa_error}")
                sys.exit(1)

            # Save tokens for future use
            garmin.client.dump(config.tokenstore)
            print(f"Login successful! Tokens saved to: {config.tokenstore}")

            return garmin


def main():
    config = Config()
    garmin = init_api(config)
    print("Garmin API initialized successfully!" if garmin else "Failed to initialize Garmin API.")

if __name__ == "__main__":
    main()