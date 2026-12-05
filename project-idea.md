# ShelfCheck Project Idea

For my final project I'm building ShelfCheck, a Django app (using uv) for anime figure collectors in the US. It lets collectors compare US retail prices against the full cost of ordering from Japan, report prices they see, and keep track of their purchases, preorders, and collection.

My full proposal is in docs/proposal.md. Please read that first since it has my users, workflows, business rules, tech stack, and what's out of scope. My professor already approved it, so I don't want to change the main idea. I just need help working through the decisions I haven't made yet.

Ask me one question at a time and stick to the decisions below. If something about one of them is unclear, you can follow up on it, but don't go into new topics that are already covered in my proposal. When we're done, give me a summary of everything we decided.

Here's what I still need to figure out:

1. **Landed cost** - Should the import fee be a percentage of just the figure's price in USD, or of the figure plus proxy fee and shipping? Also, should a store's proxy fee be a flat amount, a percentage, or both?
2. **Typical price** - Should I use the median or the average of the price reports? I'm planning to make a quick prototype to test this.
3. **Price reports** - Should price reports only be for US stores in USD? And when someone types in a yen price on the compare page, should I save it or only use it for the calculation?
4. **Managing the catalog** - Is the Django admin good enough for the admin side, with custom pages only for collectors? Or should I build custom pages for the admin too?
5. **Exchange rate** - How often should I pull the rate from the Frankfurter API, where should I save it, and what should the app show if the API is down and there's no saved rate yet?
6. **Thresholds** - Right now a price gets flagged as marked up if it's 25% or more above the typical price (after at least 3 reports), and a store gets a fee warning after 3 or more purchases come in more than 10% over the estimate. Should I keep these numbers or change them?
7. **App layout** - How should I split up the Django apps, and should the business logic go in model methods or a separate services file?
