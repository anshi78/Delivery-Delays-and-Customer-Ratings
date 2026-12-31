# Data licence and attribution

Two different licences apply in this repository. Read both before reusing anything.

## The code: MIT

Everything under `scripts/`, `sql/` and `dashboard/` is original work, available
under the MIT licence in [LICENSE](LICENSE).

## The data and every figure derived from it: CC BY-NC-SA 4.0

**Source.** Brazilian E-Commerce Public Dataset by Olist, published on Kaggle by
Olist and André Sionek.
<https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce>

**Licence.** Creative Commons Attribution-NonCommercial-ShareAlike 4.0
International (CC BY-NC-SA 4.0).
<https://creativecommons.org/licenses/by-nc-sa/4.0/>

Three conditions come with it, and they bind this repository:

- **Attribution.** Credit Olist as the source, as above.
- **NonCommercial.** Neither the data nor anything derived from it may be used
  commercially. This repository is a student portfolio study and nothing more.
- **ShareAlike.** Adapted material must carry the same licence. The aggregates in
  `outputs/`, the dashboard's datasets and the workbook in `analysis/` are adapted
  material, and are therefore published under **CC BY-NC-SA 4.0**, not MIT.

**What is not redistributed here.** The nine raw CSVs and the built `olist.db` are
excluded by `.gitignore`. Download the dataset from Kaggle yourself; the README
explains how to rebuild everything from it.

**What this project is not.** A portfolio case study on public data. It was not
commissioned by Olist, carries no endorsement from Olist, and its stakeholder roles
are assumed for the exercise. The data covers a Brazilian marketplace from September
2016 to August 2018, and nothing in it should be presented as describing a current
or non-Brazilian operation.
