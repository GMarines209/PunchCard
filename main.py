import scraper, database, spider, api, download_portrait
import argparse
import os

def cmd_serve(args):
    conn = database.get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM fighters")
    count = c.fetchone()[0]
    conn.close()

    if count == 0:
        print("database is empty...to fill the database run with the seed subcommand\n")
    api.app.run(host="0.0.0.0")

def cmd_seed(args):
    print("this may take roughly 2-4 hours. Have fun!")
    full_scrape()

def cmd_images(args):
    os.makedirs("images", exist_ok=True)
    
    sucess = 0
    none = 0
    error = 0

    all_fighters = database.get_all_fighters()
    total = len(all_fighters)

    for i, fighter in enumerate(all_fighters, start=1):
        fid = fighter['fighterid']
        name = fighter['name']

        if os.path.exists(f"images/{fid}.png"):
            continue

        print(f"[{i}/{total}] Downloading: {name}")

        slug = download_portrait.strip_name(name)
        tally = download_portrait.image_download(slug, fid)

        match tally:
            case 1:
                sucess += 1
            case 0:
                none += 1
            case None:
                error += 1

    print("Fighter profile downloads complete.")
    print(f"Sucess: {sucess}")
    print(f"No image available: {none}")
    print(f"Error: {error}")

def cmd_update(args):
    for link in spider.event_scan():
            try:
                stats = scraper.scrape_all([link])
                database.save_complete_fighter(stats[0])
            except Exception as e:
                # error handeling stuff
                print(f"    -> [!] FAILED to scrape {link}. Error: {e}")
                continue # skips the rest of this loop and moves to the next URL

def main():
    parser = argparse.ArgumentParser()
    parser.set_defaults(func=cmd_serve)

    subparsers = parser.add_subparsers(dest="command")

    serve_parser = subparsers.add_parser("serve", help="Start the Flask server")
    serve_parser.set_defaults(func=cmd_serve)

    seed_parser = subparsers.add_parser("seed", help="Scrape all fighters into the database")
    seed_parser.set_defaults(func=cmd_seed)

    images_parser = subparsers.add_parser("images", help="Download all available figher profile images")
    images_parser.set_defaults(func=cmd_images)

    update_parser = subparsers.add_parser("update", help="Run fighter scraping for the most recent fight")
    update_parser.set_defaults(func=cmd_update)

    args = parser.parse_args()
    database.init_db()
    args.func(args)
    
def full_scrape():
    print("Initializing database...")
    database.init_db()
    print("Starting crawl...\n")

    links = spider.alpha_crawl()
    stats = scraper.scrape_all(links)
    
    for fighter in stats:
        if fighter is not None:
            database.save_complete_fighter(fighter)

if __name__ == "__main__":
    main()


