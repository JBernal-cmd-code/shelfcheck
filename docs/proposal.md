**ShelfCheck:** *A Price Comparison and Collection Tracker for Anime Figure Collectors*

Jesus Bernal  
CIDM 3312 – Advanced Business Programming  
November 22, 2026

1.  **Problem and Users**

ShelfCheck will be a web application that helps collectors compare prices of anime figures between US retail (such as GameStop, Barnes & Noble, and FYE) and the full cost, including all fees, of buying from online Japanese stores/proxies (Suruga-ya, AmiAmi, and Doorzo). It will also allow people to keep records of their figure collection. The main users of this application will be collectors of anime figures in the US. Specifically, my application is tailored towards collectors who collect scale figures, prize figures, and Ichiban Kuji.

The problem my application seeks to resolve is the difficulty in knowing whether a price is fair or marked up and what the true total cost will be when buying figures. As a collector of figures myself, I have run into multiple pricing issues. When I purchase from US retail, I have noticed that the prices seem so much higher than what a Japanese online store or proxy shows. But when purchasing from these Japanese sites, I worry about the higher shipping and rising import fees that come from them. Additionally, proxy service fees and payment fees usually don't show up until checkout, so I don't know the final price right away. Because of this, it's hard to tell which option is cheaper, and I risk overpaying. This is a problem that many collectors run into, and there still isn’t an easy way to know whether US retail or ordering from Japan is the better option. Since figures vary so much in rarity and availability, sometimes US retail is better than buying from Japan.

To solve this, ShelfCheck will let collectors report the prices they see so it can show the typical price of a figure and flag any marked-up listings. It will include a cost breakdown that shows every fee upfront, which will have the exchange rate, proxy fee, shipping, and import fees. ShelfCheck will also display the US price right next to the full Japan cost so users can easily tell which option is cheaper. Finally, users will be able to log their purchases, track preorders, and keep a record of their entire collection in one place.

2.  **Core Workflows**

**Admin Manages the Catalog:**

Who: Admin

Actions: Adds or edits series, manufacturers, figures (entering the type, release date, and a photo), and stores, sets each store's fee structure and the current import fee rate, and archives outdated entries.

Result: Collectors have an accurate shared catalog with reliable store fee info to work from.

**Collector Browses the Catalog:**

Who: Collector

Actions: Searches for a figure by name, filters the results by series, figure type, or manufacturer, sorts the list (by name, release date, or typical price), and pages through the catalog.

Result: They quickly find the exact figure they are looking for and open its details page to see its typical price and price reports.

**Collector Reports a Price:**

Who: Collector

Actions: Selects a figure, picks the store where they saw it, enters the listed price and date seen, and submits the report.

Result: The figure's typical price automatically updates, and any listing that is priced significantly above the typical price gets flagged as marked up.

**Collector Compares Costs:**

Who: Collector

Actions: Opens a figure's page, enters or selects a Japanese store's yen price, and reviews the full itemized fee breakdown (exchange rate, proxy fee, shipping, and import fee) side by side against US retail prices.

Result: They can see the true total cost for each route and immediately tell which option is cheaper before buying.

**Collector Logs a Purchase:**

Who: Collector

Actions: Records a new order or preorder for a figure from a specific store, enters their estimated and actual costs, and updates the order status over time from ordered to shipped, in customs, and delivered. Collectors can also add figures they already own directly to their collection.

Result: Once the status reaches delivered, the figure is automatically added to their personal collection tracker, and ShelfCheck compares the estimated and actual costs to show whether the store charged more than expected.

Business Rules:

Landed Cost Calculation: This calculation focuses on the total Japan cost of buying a figure. The total cost will be calculated as yen price × exchange rate + proxy fee + shipping + import fee.

Marked-up flag: A reported price that is significantly above the typical price (this will be set up as 25% or more) is flagged, but only once a figure has at least 3 price reports.

Order status only moves forward: The status will move from ordered to shipped, then in customs, and lastly delivered. An order can only be cancelled before it ships.

Preorder rule: A preorder can't be marked shipped before the figure's release date.

Collection rule: An order is only added to a collector's collection once it's delivered. Collectors can also add figures they already own directly to their collection.

Locked rates: The exchange rate and import fee are saved when an order is recorded, so later rate changes don't change past orders.

Store fee warning: If at least 3 of a store's purchases come in at more than 10% higher than estimated, the store will be flagged so that collectors know to expect extra fees.

Archive rule: Catalog entries already used in collectors' records can be archived but not deleted to ensure that existing records don’t break.

Access rules: Collectors can only see and edit their own purchases and collection, and only the admin can manage the catalog and store fees. Additionally, visitors can browse the catalog without an account, but collectors must log in to report prices, log purchases, or manage their collection.

3.  **Technical Requirements**

Authentication: My application will use Django's built-in login system so collectors can register, log in, and log out. Visitors can still browse the catalog without an account, but logging in is required to report prices, log purchases, or track a collection.  
  
Authorization: Collectors can only view and edit their own purchases and collection. Only the admin can add, edit, or archive items in the shared catalog and update store fees.  
  
Data Models: The database will include one-to-many relationships like series to figures and store to purchases. It will also use a many-to-many relationship between figures and characters, since one figure can feature multiple characters and a character can appear in many figures.  
  
Validated Data Entry: Collectors and the admin will create, view, update, and delete records through Django forms with validation rules. Required fields cannot be blank, prices must be over \$0, fees cannot be negative, price report dates cannot be in the future, and uploaded photos must be valid image files.  
  
Search, Sort, Filter, Pagination: Collectors and users without accounts will be able to search figures by name, filter by series, type, or manufacturer, sort by name, release date, or typical price, and results will be paginated.  
  
Business Logic: ShelfCheck will enforce the rules from Section 2, such as the Japan landed cost formula, the 25% markup flag (after 3+ reports), forward only order statuses, and locked rates at purchases, and each rule will have its own tests.

Verification: Business rules will be built using TDD, alongside automated tests for user workflows and access rules, plus manual browser checks after each phase.

Additional Features:

External API: Pulls the live yen to USD exchange rate for the cost breakdown. I chose external API because rates change daily, so this will help keep Japan estimates accurate.

File Uploads: Lets the admin upload photos for each figure in the catalog and allows collectors to upload photos of figures in their own collection. These file uploads will help collectors since figures have similar names or different versions. Having a photo helps with this and clears up any confusion.

HTMX: Updates the US and Japan cost comparison right away when a collector changes the yen price or picks a different store. I chose HTMX because comparing prices across different stores is quicker without reloading the whole page every time.

4.  **Technology Choices**

**Python + uv**: This will be used for managing packages and the overall environment. This is required for use but is also what I have used for previous projects.

**Django**: Used for built in login, admin handling, forms, and models. This is also required but provides an easy way to handle login for collectors and admin management.

**SQLite**: Since I’m using Django, this is the default database. This will require no setup and is really simple for handling new development on projects.

**Tailwind CSS + DaisyU**I: This is used for styling the app with pre-made components that make it easier for me to develop my project. This has also been a big part of previous projects, which is why I chose to use it.

**HTMX:** Updates the US to Japan cost comparison when changing prices or stores. I chose HTMX since this will handle comparing numbers quickly without having to reload the page for each change.

**Pillow:** Needed for handling photo uploads through Django to accept and check images that are uploaded. This will help me in easily handling photo uploads when working on the catalog and collections.

**Requests**: Used to call the external exchange rate API from Python. I chose this since it is a simple and reliable way to get web data.

**Frankfurter API:** This provides free yen to USD exchange rates for my cost calculator. I’ve never used this API before and will still require a fair amount of research. Since I haven’t fully used it, I’ll have to test that it supports yen to USD properly and decide what to do if it’s ever down. I did choose it because it’s free and doesn’t require an API key for use.

**Pytest:** Used for running automated tests and handling TDD. Pytest has been used throughout our course and has been simple to use, which is why I chose it.

**Ruff:** Will be used for checking code formatting and lint checks. Like Pytest, Ruff has also been used throughout the course and I wanted to continue using it. This is also required from the instructions.

.env: This will store keys and local settings that I do not want pushed to GitHub. I chose this as we have used it for previous projects, but also because it has worked well in keeping data hidden properly. I'll also include a. env.example file so others can see which settings they need without seeing my real values."

GitHub: This will host public repository and is also required by the instructions.

Claude Code: Claude is the AI agent we have been using throughout the course and will be used throughout the creation of my project.

Unresolved questions I’ll have to look into are how the Frankfurter API handles yen to USD conversions, as I mentioned earlier. I'll also have to investigate a fallback for if the API ever goes down. I also need to test the thresholds in my business rules. Right now, if a price is 25% more than the typical price, it gets a markup flag, and the store warning triggers when at least 3 purchases come in more than 10% over the estimate. I am considering adjusting these, but I first have to build and test them in my project.

5.  **Feasibility and Scope**

When I first started thinking of ideas for this project, I was initially thinking about making an application that centered around my current work in IT. I work as an End User Support Specialist on campus and was thinking of making an application that would handle equipment checkout or a ticketing system that is like what help desk has. While both were interesting to me, I wanted to do something that was more tailored to my personal interests away from work. My biggest hobby is collecting figures and that’s what I wanted my idea to be about. I also have been running into issues with figuring out the best place to buy my figures and handling their pricing. ShelfCheck is a project I genuinely want to build, and I think it would help with my own collection. I also thought about making a bigger version for all kinds of collectibles like plushies, cards, and manga, but I kept it to anime figures since that is what I know best. On top of that, I kept it focused on US collectors rather than worldwide because I am dealing with USD conversions and US import fees.

There are a couple of things that could impact ShelfCheck’s workflows. The first and main one is if the exchange rate API I decide to use goes down. I mentioned this above as a concern, but if this does happen, cost comparison will break and this will impact cost accuracy and comparison usage. To prepare for this, I am planning on a fallback to use the last saved exchange rate so that my application is still usable. The next factor that can impact my application is that many Japanese online stores and proxies don’t have public APIs, so I can’t pull price data from these sites automatically. ShelfCheck will rely on collectors entering prices manually and the admin setting the store fee rates. This can easily lead to mistyped price reports or unreliable data. I am working to avoid this by requiring at least 3 reports before a markup flag appears and allowing the admin to remove bad report entries. Finally, real US import fee rules are complicated and keep changing, which can throw off the total cost estimate. Instead of trying to track real tariff codes, I will use a simple percentage rate that the admin sets along with the date it took effect, so the cost breakdown still works when rates change.

With everything that I planned so far, there are some features that I was initially considering but that are out of scope due to time and complexity. One feature that ShelfCheck won’t have is allowing collectors to buy figures from it. ShelfCheck is meant to help collectors find the best price for their wanted figures and keep track of their collection, not act as a store or marketplace to buy from. It also won't include automatic price scraping to pull prices from sites like Suruga-ya, since collectors will enter those prices manually. Finally, a DRF API and online deployment are out of scope as well. ShelfCheck will run locally, and I already have three additional features planned for the project.
