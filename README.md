Not counting mass pardons by proclamation or Gerald Ford's Vietnam clemency board, Joe Biden granted clemency 4,245 times in four years, more than any other US president since 1900. Franklin Roosevelt, second with 3,687, took twelve. Biden's were nearly all commutations, which shorten a sentence; Roosevelt's were mostly pardons, which forgive the crime. The counts are the US Department of Justice's.

## What stands out

- **Most clemency now comes at the very end.** Four of the last five presidents to leave office made more than half their grants in their final three and a half months: Bill Clinton 56%, Barack Obama 61%, Donald Trump 84% in his first term, Biden 96%. George W. Bush made 19%.
- **Far fewer petitions succeed.** Presidents granted about 30 of every 100 petitions they settled between 1900 and 1979, 15 in the 1980s and about 5 from 1990 to 2019. From 2020 to January 2025 it was 14, mostly from Biden's last months. By president, it was highest under Harry Truman and John F. Kennedy (41 each) and lowest under George W. Bush (2).
- **Length of term matters.** Biden made about 1,060 grants a year, Warren Harding 390, Franklin Roosevelt 310 and George H.W. Bush 19.
- **Trump's second term:** 201 pardons and 31 commutations up to 14 December 2026, not counting two proclamations.

## Data

- `clemency-by-president.csv`: totals, grants per year and share of petitions granted.
- `clemency-by-fiscal-year.csv`: the same by fiscal year, 1900 to January 2025, with petitions pending, received, denied and closed.
- `petitions-by-type.csv`: pardon and commutation petitions separately, from 1967.
- `grants-since-2025.csv`: Trump's second term by date.
- `mass-clemency.csv`: seven large grants the counts leave out.

## Caveats

- **Mass pardons are not in the counts.** Justice leaves out Jimmy Carter's pardon of Vietnam draft offenders, clemency for about 13,000 people through Gerald Ford's clemency board, Biden's pardons for marijuana possession and for military convictions over consensual sex, and Trump's for the events of 6 January 2021 (about 1,270 people had been convicted) and for the 2020 election. `mass-clemency.csv` lists these and is not complete.
- **The share granted** is grants divided by petitions granted, denied or closed without action, including those left by earlier presidents. Since at least 1990 it counts some people who never petitioned, which raises it.
- **Before 1945 whole fiscal years go to one president**, so handover years mix two; the `note` column says which. Justice counts April to June 1945 under both Roosevelt and Truman. We took the 109 repeated grants out of Roosevelt's total, which would otherwise be 3,796.
- **Trump's second term comes from a different page**, a list of names, so it has no petition figures. Four "Amended" entries repeat people already listed and are not counted.

## Source and licence

US Department of Justice, Office of the Pardon Attorney: [Clemency Statistics](https://www.justice.gov/pardon/clemency-statistics) (updated 23 January 2025) and [Clemency Grants by President Donald J. Trump](https://www.justice.gov/pardon/clemency-grants-president-donald-j-trump-2025-present) (updated 14 December 2026), retrieved 23 December 2026. The second page has since lost its list: it was blank on 26 December 2026. Our copy from 23 December is in [`archive/`](https://github.com/datasets/us-presidential-pardons/tree/main/archive). Justice says that, unless otherwise indicated, information on its websites "is in the public domain and may be copied and distributed without permission". See also [presidential vetoes](https://datahub.io/core/us-presidential-vetoes).

## Upkeep

Updated monthly. Justice adds to its list as grants are made, but has not updated the statistics tables since January 2025.
