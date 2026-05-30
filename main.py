import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
import time
import mysql.connector
from datetime import datetime
import re
import os

# 🛠️ DB connection
try:
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="eisha@432",
        database="MoviesDB"
    )
    cursor = db.cursor()
    print("✅ Connected to database.")
except mysql.connector.Error as err:
    print(f"❌ Database error: {err}")
    exit()

# Create screenshots directory if not exists
if not os.path.exists("screenshots"):
    os.makedirs("screenshots")


# === IMDb Scraper ===
def scrape_imdb_movie(movie_title):
    imdb_driver = None
    try:
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.common.keys import Keys
        import undetected_chromedriver as uc

        imdb_driver = uc.Chrome()
        imdb_driver.get("https://www.imdb.com")

        print(f"🔍 Searching IMDb for: {movie_title}")

        # Find search box and search
        search_box = WebDriverWait(imdb_driver, 15).until(
            EC.presence_of_element_located((By.ID, "suggestion-search"))
        )
        search_box.clear()
        search_box.send_keys(movie_title)
        search_box.send_keys(Keys.RETURN)
        time.sleep(3)

        # Wait for search results and click first result
        first_result = WebDriverWait(imdb_driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='/title/tt']"))
        )
        first_result.click()
        time.sleep(3)

        # Wait for page to load
        WebDriverWait(imdb_driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='hero__pageTitle']"))
        )

        # Extract title
        try:
            title_elem = imdb_driver.find_element(By.CSS_SELECTOR, "[data-testid='hero__pageTitle'] span")
            title = title_elem.text.strip()
        except:
            title = movie_title
        print(f"  📝 Title: {title}")

        # Extract description/plot
        description = None
        try:
            # Try different selectors for plot
            plot_selectors = [
                "[data-testid='plot-xl'] span",
                "[data-testid='plot-l'] span",
                "[data-testid='plot-xs_to_m'] span",
                ".sc-9a16f31-0 span"
            ]
            for selector in plot_selectors:
                try:
                    desc_elem = imdb_driver.find_element(By.CSS_SELECTOR, selector)
                    description = desc_elem.text.strip()
                    if description:
                        break
                except:
                    continue
        except Exception as e:
            print(f"  ⚠️ Could not extract description: {e}")

        print(f"  📖 Description: {description[:100] if description else 'None'}...")

        # Extract rating
        rating = None
        try:
            rating_elem = imdb_driver.find_element(By.CSS_SELECTOR,
                                                   "[data-testid='hero-rating-bar__aggregate-rating__score']")
            rating_text = rating_elem.text.strip()
            # Extract just the number (e.g., "7.2/10" -> "7.2")
            if '/' in rating_text:
                rating = rating_text.split('/')[0]
            else:
                rating = rating_text
        except:
            try:
                rating_elem = imdb_driver.find_element(By.CSS_SELECTOR, ".sc-a3dab77e-2 .sc-a30a09c4-1")
                rating = rating_elem.text.strip()
            except:
                rating = None
        print(f"  ⭐ Rating: {rating}")

        # Extract poster URL
        poster_url = None
        try:
            poster_img = imdb_driver.find_element(By.CSS_SELECTOR, ".ipc-image[alt*='Poster']")
            poster_url = poster_img.get_attribute("src")
        except:
            try:
                poster_img = imdb_driver.find_element(By.CSS_SELECTOR, ".ipc-media__img img.ipc-image")
                poster_url = poster_img.get_attribute("src")
            except:
                pass
        print(f"  🖼️ Poster: {poster_url[:50] if poster_url else 'None'}...")

        # Extract trailer URL
        trailer_url = None
        try:
            trailer_link = imdb_driver.find_element(By.CSS_SELECTOR, "[data-testid='hero-media__video-container'] a")
            trailer_url = trailer_link.get_attribute("href")
        except:
            try:
                trailer_link = imdb_driver.find_element(By.CSS_SELECTOR, "a[href*='/video/']")
                trailer_url = trailer_link.get_attribute("href")
            except:
                pass
        print(f"  🎬 Trailer: {trailer_url[:50] if trailer_url else 'None'}...")

        # Extract genres/movie type
        movie_type = None
        try:
            genre_selectors = [
                ".ipc-chip-list__scroller .ipc-chip__text",
                "[data-testid='interests'] .ipc-chip__text",
                ".sc-9a16f31-5 .ipc-chip__text"
            ]
            genres = []
            for selector in genre_selectors:
                genre_elems = imdb_driver.find_elements(By.CSS_SELECTOR, selector)
                if genre_elems:
                    genres = [g.text.strip() for g in genre_elems[:3]]
                    if genres:
                        break
            if genres:
                movie_type = ", ".join(genres)
        except:
            pass
        print(f"  🏷️ Genres: {movie_type}")

        # Insert into database
        if title and rating:
            cursor.execute("""
                INSERT INTO Movies (title, description, rating, PosterURL, TrailerURL, Movie_Type)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (title, description[:500] if description else None, rating, poster_url, trailer_url, movie_type))
            movie_id = cursor.lastrowid
            db.commit()
            print(f"  ✅ Inserted movie: {title} (ID: {movie_id})")
            return movie_id
        else:
            print(f"  ⚠️ Missing required info for {movie_title}. Title: {title}, Rating: {rating}")
            return None

    except Exception as e:
        print(f"❌ IMDb scraping failed for {movie_title}: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        if imdb_driver:
            try:
                imdb_driver.quit()
            except:
                pass
def setup_driver():
    """Setup undetected Chrome driver"""
    options = uc.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    options.add_argument("--disable-features=WebRTC")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--start-maximized")

    driver = uc.Chrome(version_main=148, options=options)
    return driver


def select_cinema(driver, cinema_name="Burjuman"):
    """Select cinema from the modal"""
    try:
        time.sleep(2)

        # Find all cinema cards and click the matching one
        cinema_cards = driver.find_elements(By.XPATH,
                                            "//div[contains(@class, 'cursor-pointer')][.//div[contains(@class, 'font-effra')]]")

        print(f"📋 Found {len(cinema_cards)} cinemas")

        for card in cinema_cards:
            try:
                name_elem = card.find_element(By.XPATH, ".//div[contains(@class, 'font-effra')]")
                name = name_elem.text.strip()
                print(f"  Found: {name}")

                if cinema_name in name:
                    # Scroll to and click
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", card)
                    time.sleep(1)
                    driver.execute_script("arguments[0].click();", card)
                    print(f"✅ Selected: {name}")
                    driver.save_screenshot("screenshots/cinema_selected.png")
                    return True
            except:
                continue

        print(f"❌ Cinema '{cinema_name}' not found")
        return False

    except Exception as e:
        print(f"❌ Failed to select cinema: {e}")
        return False


def click_save_button(driver):
    """Click the Save button - Fixed for stale element"""
    try:
        # Scroll to bottom to find Save button
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)

        # Re-find the Save button just before clicking (avoid stale element)
        save_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(
                (By.XPATH, "//button[contains(@class, 'bg-maf-primary-blue-600')][contains(text(), 'Save')]"))
        )

        print("✅ Save button found, attempting to click...")

        # Scroll to button
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", save_button)
        time.sleep(1)

        # Try JavaScript click first (most reliable)
        driver.execute_script("arguments[0].click();", save_button)
        print("✅ Save button clicked")

        time.sleep(3)
        return True

    except Exception as e:
        print(f"❌ Failed to click Save button: {e}")
        # Try alternative: Press ESC to close modal
        try:
            ActionChains(driver).send_keys(Keys.ESCAPE).perform()
            print("✅ Closed modal with ESC key")
            time.sleep(2)
            return True
        except:
            return False


def navigate_to_now_showing(driver):
    """Navigate to Now Showing (New Movies) page through dropdown menu"""
    try:
        print("\n🔍 Looking for Movies dropdown menu...")

        # Wait for the page to be fully loaded
        time.sleep(2)

        # Method 1: Click using the exact text "Movies"
        try:
            movies_dropdown = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Movies')]"))
            )
            movies_dropdown.click()
            print("✅ Clicked on Movies dropdown")
        except:
            # Method 2: Using partial class name
            movies_dropdown = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//*[contains(@class, 'nav-link') and contains(text(), 'Movies')]"))
            )
            movies_dropdown.click()
            print("✅ Clicked on Movies dropdown (alternative method)")

        time.sleep(2)
        driver.save_screenshot("screenshots/movies_dropdown_clicked.png")

        # Click on "Now Showing" using the h6 tag
        try:
            # Method 1: Click using the exact text "Now Showing"
            now_showing = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//h6[contains(text(), 'Now Showing')]"))
            )
            now_showing.click()
            print("✅ Clicked on Now Showing")
        except:
            # Method 2: Click using the parent div or link
            now_showing = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//a[contains(@href, '/movies/whatson')]"))
            )
            now_showing.click()
            print("✅ Clicked on Now Showing (using href)")

        time.sleep(3)
        driver.save_screenshot("screenshots/now_showing_page.png")
        print("✅ Successfully navigated to Now Showing page")
        return True

    except Exception as e:
        print(f"❌ Failed to navigate to Now Showing: {e}")
        driver.save_screenshot("screenshots/navigation_error.png")
        return False


def scrape_now_showing_movies(driver):
    """Scrape movies from the Now Showing page based on the actual HTML structure"""
    try:
        # Wait for movie containers to load - using the correct selector from your HTML
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located(
                (By.XPATH, "//a[contains(@href, '/movies/') and contains(@class, 'relative')]"))
        )

        # Find all movie links (these are the clickable movie cards)
        movie_links = driver.find_elements(By.XPATH,
                                           "//a[contains(@href, '/movies/') and contains(@class, 'relative')]")

        # Remove duplicates (each movie appears twice - mobile and desktop view)
        unique_movies = {}
        for link in movie_links:
            href = link.get_attribute('href')
            if href and '/movies/' in href:
                unique_movies[href] = link

        print(f"\n🎬 Found {len(unique_movies)} unique movies on Now Showing page")

        movie_data = []

        for idx, (movie_url, movie_element) in enumerate(unique_movies.items(), 1):
            try:
                print(f"\n📽️ Processing movie {idx}/{len(unique_movies)}...")

                # Extract movie title from alt attribute of poster image
                title = None
                try:
                    # Get poster image and extract alt text
                    poster_img = movie_element.find_element(By.TAG_NAME, "img")
                    alt_text = poster_img.get_attribute("alt")
                    if alt_text and "Movie Poster" in alt_text:
                        title = alt_text.replace("Movie Poster", "").strip()
                    print(f"  Title: {title}")
                except Exception as e:
                    print(f"  ⚠️ Could not extract title: {e}")
                    # Try to get title from URL as fallback
                    if movie_url:
                        title = movie_url.split('/')[-1].replace('-', ' ').title()
                    if not title:
                        continue

                # Extract classification (PG15, PG13, etc.)
                classification = None
                try:
                    # Look for the classification in the movie card
                    class_elem = movie_element.find_element(By.XPATH, ".//h6[contains(@class, 'text-maf-white')]")
                    classification = class_elem.text.strip()
                    print(f"  Classification: {classification}")
                except:
                    print(f"  Classification: Not specified")

                # Extract movie slug from URL
                movie_slug = None
                if movie_url:
                    movie_slug = movie_url.split('/')[-1].split('#')[0]
                    print(f"  Slug: {movie_slug}")

                # Extract poster URL
                poster_url = None
                try:
                    poster_img = movie_element.find_element(By.TAG_NAME, "img")
                    poster_url = poster_img.get_attribute("src")
                    # Clean up the URL
                    if poster_url and '?w=' in poster_url:
                        poster_url = poster_url.split('?w=')[0]
                    print(f"  Poster: {poster_url[:80]}..." if poster_url else "  Poster: None")
                except Exception as e:
                    print(f"  Poster: Not found - {e}")

                # Check if movie exists in database
                cursor.execute("SELECT id, title FROM Movies WHERE title LIKE %s LIMIT 1", (f"%{title}%",))
                movie_row = cursor.fetchone()

                if not movie_row:
                    print(f"  ⚠️ Movie '{title}' not in database. Scraping from IMDb...")
                    movie_id = scrape_imdb_movie(title)
                    if not movie_id:
                        print(f"  ⏭️ Skipping movie '{title}' - IMDb scraping failed")
                        continue
                else:
                    movie_id = movie_row[0]
                    print(f"  ✅ Movie already in database (ID: {movie_id})")

                # Get showtimes for this movie by navigating to its page
                showtimes_data = []
                try:
                    # Store current window
                    original_window = driver.current_window_handle

                    # Open movie page in new tab
                    driver.execute_script("window.open('');")
                    driver.switch_to.window(driver.window_handles[-1])
                    driver.get(movie_url)
                    time.sleep(3)

                    # Scrape showtimes from the movie's page
                    showtimes_data = scrape_movie_showtimes(driver, movie_id, title)

                    # Close tab and switch back
                    driver.close()
                    driver.switch_to.window(original_window)
                    time.sleep(1)

                except Exception as e:
                    print(f"  ⚠️ Could not fetch showtimes: {e}")

                # Get cinema location
                cursor.execute("SELECT id FROM cinema_locations LIMIT 1")
                cinema_row = cursor.fetchone()

                if cinema_row:
                    cinema_id = cinema_row[0]
                else:
                    # Insert default cinema
                    cursor.execute("""
                        INSERT INTO cinema_locations (name, area, cinema_brand_id)
                        VALUES ('VOX Cinemas', 'UAE', (SELECT id FROM cinema_brands WHERE name = 'vox' LIMIT 1))
                    """)
                    db.commit()
                    cinema_id = cursor.lastrowid
                    print(f"  📍 Added default cinema (ID: {cinema_id})")

                # Save showtimes to database
                showtimes_saved = 0
                for show in showtimes_data:
                    try:
                        # Parse showtime
                        parsed_time = parse_showtime(show)
                        if parsed_time:
                            # Check if showtime already exists
                            cursor.execute("""
                                SELECT id FROM showtimes 
                                WHERE MovieId = %s AND CinemaId = %s AND ShowTime = %s
                                LIMIT 1
                            """, (movie_id, cinema_id, parsed_time))

                            if not cursor.fetchone():
                                cursor.execute("""
                                    INSERT INTO showtimes (MovieId, CinemaId, ShowTime, ReleaseDate)
                                    VALUES (%s, %s, %s, CURDATE())
                                """, (movie_id, cinema_id, parsed_time))
                                showtimes_saved += 1
                    except Exception as e:
                        print(f"    ⚠️ Error saving showtime '{show}': {e}")

                db.commit()
                print(f"  ✅ Saved {showtimes_saved} showtimes for '{title}'")

                movie_data.append({
                    'title': title,
                    'slug': movie_slug,
                    'classification': classification,
                    'poster_url': poster_url,
                    'movie_url': movie_url,
                    'movie_id': movie_id,
                    'showtimes': showtimes_data
                })

            except Exception as e:
                print(f"  ❌ Error processing movie {idx}: {e}")
                import traceback
                traceback.print_exc()
                continue

        print(f"\n✅ Successfully processed {len(movie_data)} movies")
        return movie_data

    except Exception as e:
        print(f"❌ Error scraping now showing movies: {e}")
        import traceback
        traceback.print_exc()
        return []


def scrape_movie_showtimes(driver, movie_id, movie_title):
    """Scrape showtimes from a movie's individual page"""
    showtimes = []

    try:
        # Wait for page to load
        time.sleep(2)

        # Look for showtime buttons or elements
        # Common selectors for showtimes on VOX
        selectors = [
            "//button[contains(@class, 'showtime')]",
            "//div[contains(@class, 'show-time')]",
            "//span[contains(@class, 'time')]",
            "//div[contains(@data-testid, 'showtime')]",
            "//a[contains(@href, 'showtime')]",
            "//time"
        ]

        for selector in selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    text = elem.text.strip()
                    if text and re.search(r'\d{1,2}:\d{2}', text):
                        showtimes.append(text)
                if showtimes:
                    print(f"    Found {len(showtimes)} showtimes using selector: {selector}")
                    break
            except:
                continue

        # If no showtimes found, try to click "Showtimes" button if present
        if not showtimes:
            try:
                showtime_btn = driver.find_element(By.XPATH,
                                                   "//button[contains(text(), 'Showtimes') or contains(text(), 'Book')]")
                driver.execute_script("arguments[0].click();", showtime_btn)
                time.sleep(2)

                # Re-scan for showtimes
                for selector in selectors:
                    elements = driver.find_elements(By.XPATH, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        if text and re.search(r'\d{1,2}:\d{2}', text):
                            showtimes.append(text)
                    if showtimes:
                        break
            except:
                pass

        print(f"    Total showtimes found: {len(showtimes)}")

    except Exception as e:
        print(f"    Error scraping showtimes: {e}")

    return showtimes


def parse_showtime(time_str):
    """Parse showtime string to MySQL time format"""
    try:
        # Match time patterns
        patterns = [
            (r'(\d{1,2}):(\d{2})\s*(AM|PM|am|pm)', 3),  # 2:30 PM
            (r'(\d{1,2}):(\d{2})', 2),  # 14:30
            (r'(\d{1,2})\s*(AM|PM|am|pm)', 2)  # 7 PM
        ]

        for pattern, groups in patterns:
            match = re.search(pattern, time_str)
            if match:
                if groups == 3:
                    hour = int(match.group(1))
                    minute = int(match.group(2))
                    ampm = match.group(3).upper()

                    if ampm == "PM" and hour != 12:
                        hour += 12
                    elif ampm == "AM" and hour == 12:
                        hour = 0

                    return f"{hour:02d}:{minute:02d}:00"
                elif groups == 2:
                    if ':' in time_str:
                        parts = time_str.split(':')
                        hour = int(parts[0])
                        minute = int(parts[1].split()[0]) if parts[1].split() else int(parts[1])
                        return f"{hour:02d}:{minute:02d}:00"
                    else:
                        hour = int(match.group(1))
                        return f"{hour:02d}:00:00"

        return None

    except Exception as e:
        print(f"    Error parsing time '{time_str}': {e}")
        return None


def scrape_showtimes_from_page(driver, movie_id, movie_title):
    """Scrape showtimes from a movie's showtimes page"""
    showtimes_list = []

    try:
        # Look for showtime containers
        # Common selectors for showtimes
        selectors = [
            "//div[contains(@class, 'showtime')]//button",
            "//div[contains(@class, 'times')]//span",
            "//div[contains(@class, 'session-times')]//a",
            "//time",
            "//div[contains(@class, 'show-time')]"
        ]

        for selector in selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    text = elem.text.strip()
                    if text and any(char.isdigit() for char in text):
                        showtimes_list.append(text)
                if showtimes_list:
                    break
            except:
                continue

        # Also look for cinema location
        try:
            cinema_location = driver.find_element(By.XPATH, "//div[contains(@class, 'cinema-name')]").text.strip()
            print(f"    Cinema: {cinema_location}")
        except:
            pass

        print(f"    Found {len(showtimes_list)} showtimes for '{movie_title}'")

    except Exception as e:
        print(f"    Error scraping showtimes: {e}")

    return showtimes_list
def main():
    driver = setup_driver()

    try:
        print("🌐 Loading VOX website...")
        driver.get("https://uae.voxcinemas.com/")
        time.sleep(5)

        # Handle cookie consent
        try:
            cookie_accept = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Accept All Cookies')]"))
            )
            cookie_accept.click()
            print("✅ Cookies accepted")
            time.sleep(2)
        except:
            print("No cookie consent needed")

        driver.save_screenshot("screenshots/00_initial_page.png")

        # Click on cinema selector (top bar showing current location)
        print("\n🔍 Looking for cinema selector...")

        try:
            # Find the location selector in the header
            location_selector = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH,
                                            "//div[contains(@class, 'hover:cursor-pointer')]//div[contains(@class, 'appearance-none')]/parent::div"))
            )

            driver.execute_script("arguments[0].click();", location_selector)
            print("✅ Cinema selector clicked")
            time.sleep(3)

            driver.save_screenshot("screenshots/01_modal.png")

            # Select Burjuman cinema
            if not select_cinema(driver, "Burjuman"):
                print("❌ Failed to select cinema")
                return

            # Click Save button
            if not click_save_button(driver):
                print("⚠️ Save button click failed, but continuing...")

            # Wait for page to update
            time.sleep(3)
        except Exception as e:
            print(f"⚠️ Could not select cinema: {e}")
            print("Continuing with default location...")

        # Navigate to Now Showing page
        if not navigate_to_now_showing(driver):
            print("❌ Failed to navigate to Now Showing page")
            return

        # Scrape movies from Now Showing page
        movies_data = scrape_now_showing_movies(driver)

        # Print final result
        print(f"\n{'=' * 60}")
        print(f"✅ VOX scraping completed successfully!")
        print(f"📊 Total movies scraped: {len(movies_data)}")
        print(f"{'=' * 60}")

        for movie in movies_data:
            print(f"🎬 {movie['title']} - {len(movie.get('showtimes', []))} showtimes")

    except Exception as e:
        print(f"❌ VOX scraping failed: {e}")
        import traceback
        traceback.print_exc()
        driver.save_screenshot("screenshots/fatal_error.png")

    finally:
        driver.quit()
        cursor.close()
        db.close()
        print("🔒 Browser closed, DB connection closed.")


if __name__ == "__main__":
    main()

