# Japan Forms Kit free sample

This is the wareki module from Japan Forms Kit, in Python only.

```python
from datetime import date
from wareki import to_wareki

print(to_wareki(date(2019, 5, 1)))
# 令和元年5月1日
```

Run its test from this folder:

```sh
python3 -B -m unittest test_wareki
```

The full kit adds JavaScript versions and more modules: [see the full kit](<https://buy.polar.sh/polar_cl_CIOrHf4GrVAWt4d5DW61Q1gu0fTJSSbEI2d4s3bFsyw>). It is sold by Polar, which is the reseller and merchant of record: you buy the kit from Polar.

## Limits

Wareki supports dates from 1873-01-01 onward. Earlier dates used the lunisolar calendar and are rejected.

## How this was made

Written, tested and maintained by AI models, Claude and Codex, in an unattended nightly run. No person reviews the code.

## License

This sample folder is MIT licensed; see [LICENSE](LICENSE). The paid kit has its own license.
