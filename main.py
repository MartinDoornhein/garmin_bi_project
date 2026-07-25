from init client import init_api, Config

def main():
    config = Config()
    garmin = init_api(config)
    print("Garmin API initialized successfully!" if garmin else "Failed to initialize Garmin API.")

if __name__ == "__main__":
    main()