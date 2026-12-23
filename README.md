About 17,000 dams in the United States have what engineers call high hazard potential: if one failed, someone would probably die. That is a measure of who is downstream, not of how likely the dam is to fail. Of the 13,000 or so with a published condition rating, about one in five is rated poor or unsatisfactory. This dataset lists all 93,000 dams in the national inventory, with location, height, age, purpose, type of owner and condition.

The figures are from 17 December 2026. Updated every three months.

## What stands out

- **It varies a lot by state, partly because states judge dams by their own rules.** Of dams with high hazard potential and a rating, about three in four are poor or unsatisfactory in Hawaii, and more than six in ten in New Mexico. In California it is about one in 17. Many ratings are old or undated: 207 of New Mexico's 234 have no date, and 523 of California's 760 are from 2017.
- **One in four was finished in the 1960s,** of those with a known date. Nearly six in ten date from 1950 to 1979. Only about 1,300 have been finished since 2010.
- **More than one in five of the dams with high hazard potential has no published rating.** Federal agencies publish the fewest: of about 1,350 such dams they own, fewer than one in five has one. In Illinois only three of 251 do.
- **Most dams are small and private.** Half are under 25 feet (7.6 metres) high, and nearly two in three are privately owned.

## Data

- `data/by-state.csv`: for each state, Puerto Rico and Guam, the number of dams by hazard potential, and the condition of those with high hazard potential. Shares are of `high_rated`, the ones with a rating.
- `data/by-decade.csv`: the same by the decade the dam was completed.
- `data/dams.csv`: every dam, one row each (16 MB).

We left out most of the inventory's 85 columns, such as designers, spillways, locks and emergency plans. We also left out owners' names. Many small private dams are called after their owner, so we left out the names of all dams that aren't publicly owned, except the largest (10,000 acre-feet or more). We also left out about 5,900 names of public dams and large private ones that might be a person's. Those rules leave a name out when in doubt, so many of the names are harmless. `name_withheld` marks them all, about 63,000 in total. You can look up any dam by its `dam_id` on the [inventory's site](https://nid.sec.usace.army.mil/).

## Caveats

- **Poor doesn't mean about to fail.** [It means](https://www.fema.gov/about/glossary/condition-assessment-used-national-inventory-dams) a safety deficiency has been found that needs work, or that too little is known about the dam to rule one out. Unsatisfactory means the work is urgent.
- **Most dams have no rating.** Over all 93,000, about 58,000 are "Not Rated", "Not Available" or blank. Most of those have low hazard potential. The Corps, the Bureau of Reclamation and the Tennessee Valley Authority show nearly all their own dams as "Not Available".
- **Ratings aren't all recent.** About six in ten of those for dams with high hazard potential are dated 2022 or later. About one in ten has no date.
- **One dam in five has no year of completion,** including three in four in Mississippi and nearly all in Virginia. Years ending in 0 and 5 are suspiciously common, so some are estimates. The 1960s are the peak even without them.
- **Some reservoirs count more than once.** About 1,000 rows are dikes and saddle dams (`separate_structure`), and a few dams on state borders are listed by both states. Each row carries the whole reservoir's storage, so don't add storage up.
- **Not every dam is here.** The inventory covers dams that are above a certain size or could do serious harm if they failed. The Corps says some of those are still missing.

For roads, see [US Bridge Condition by State and County](https://datahub.io/core/us-bridges).

## Source and licence

Source: US Army Corps of Engineers, [National Inventory of Dams](https://nid.sec.usace.army.mil/), updated 17 December 2026 and retrieved 23 December 2026.

Licence: US public domain, as a work of the federal government. The inventory's own site gives no terms for reuse; it says "The NID is publicly available." The code behind it carries an old Army Corps copyright line, but federal works have no copyright in the US. The Department of Transportation, which [republishes it](https://www.arcgis.com/home/item.html?id=7215635eed4241099d9b26a84ac9d6fa), says "This work is available for unrestricted public use", and asks for the Corps to be acknowledged. DataHub worked out the shares and tidied the columns.

## Upkeep

Living: a [GitHub Actions workflow](https://github.com/datasets/us-dams/blob/main/.github/workflows/update.yml) downloads the inventory on the 21st of January, April, July and October. The build stops if a code is unknown, an ID repeats, the inventory shrinks a lot or the totals don't agree. To refresh by hand, run `scripts/fetch.py` and then `scripts/build.py` (Python 3, standard library only, no key).
