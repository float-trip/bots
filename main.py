import sys

from bots.data import config


def run_mg(site):
    import bots.mg.bot as mg

    if site == "rdrama":
        from bots.data import marseygen_data as data
    elif site == "wpd":
        from bots.data import marseygen_wpd_data as data

    print("Running Marseygen.")
    mg.run(config[site]["url"], config["marseygen"][site]["token"], data)
    print("-----------------------------")


def run_bb():
    import bots.bb.bot as bb

    print("Running Bussyboy.")
    bb.run()
    print("-----------------------------")


def main():
    if sys.argv[1] == "mg":
        run_mg(sys.argv[2])
    elif sys.argv[1] == "bb":
        run_bb()
    else:
        sys.exit("Invalid argument")


if __name__ == "__main__":
    main()
