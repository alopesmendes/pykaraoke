# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/alopesmendes/pykaraoke/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                                                                                    |    Stmts |     Miss |   Cover |   Missing |
|---------------------------------------------------------------------------------------- | -------: | -------: | ------: | --------: |
| adapters/inbound/api/karaoke/authentication.py                                          |       68 |        2 |     97% |     28-29 |
| adapters/inbound/api/karaoke/parsers/guest\_csv\_parser.py                              |       44 |        4 |     91% |38-39, 69-70 |
| adapters/inbound/api/karaoke/permissions.py                                             |       59 |        5 |     92% |41, 67-68, 86-87 |
| adapters/inbound/api/karaoke/serializers/guest\_serializers.py                          |       34 |        2 |     94% |    21, 23 |
| adapters/inbound/api/karaoke/views/event\_views.py                                      |       78 |        2 |     97% |     68-69 |
| adapters/inbound/api/karaoke/views/participant\_views.py                                |       31 |        2 |     94% |     52-53 |
| adapters/inbound/api/karaoke/views/participation\_views.py                              |       85 |        4 |     95% |163-164, 191-192 |
| adapters/inbound/api/karaoke/views/password\_reset\_views.py                            |       82 |        4 |     95% |170-171, 195-196 |
| adapters/inbound/api/karaoke/views/song\_views.py                                       |       79 |        2 |     97% |   145-146 |
| adapters/inbound/api/karaoke/views/verification\_views.py                               |       81 |        3 |     96% |107, 132-133 |
| adapters/inbound/cli/management/commands/demote\_admin.py                               |       14 |        2 |     86% |     17-18 |
| adapters/outbound/db/karaoke/models/ban\_model.py                                       |       12 |        2 |     83% |     32-33 |
| adapters/outbound/db/karaoke/models/duet\_request\_model.py                             |       15 |        1 |     93% |        28 |
| adapters/outbound/db/karaoke/models/event\_model.py                                     |       15 |        1 |     93% |        25 |
| adapters/outbound/db/karaoke/models/participant\_model.py                               |       19 |        1 |     95% |        48 |
| adapters/outbound/db/karaoke/models/participation\_model.py                             |       21 |        1 |     95% |        40 |
| adapters/outbound/db/karaoke/models/password\_reset\_request\_model.py                  |       15 |        1 |     93% |        27 |
| adapters/outbound/db/karaoke/models/password\_reset\_token\_model.py                    |       11 |        1 |     91% |        20 |
| adapters/outbound/db/karaoke/models/song\_model.py                                      |       21 |        1 |     95% |        34 |
| adapters/outbound/db/karaoke/models/verification\_code\_model.py                        |       12 |        1 |     92% |        21 |
| adapters/outbound/db/karaoke/repositories/duet\_request\_repository\_impl.py            |       30 |        1 |     97% |        29 |
| adapters/outbound/db/karaoke/repositories/participant\_repository\_impl.py              |      120 |        2 |     98% |    43, 64 |
| adapters/outbound/db/karaoke/repositories/song\_repository\_impl.py                     |       41 |        1 |     98% |        35 |
| adapters/outbound/external/song\_metadata\_gateway\_impl.py                             |       42 |        4 |     90% | 31, 37-39 |
| application/karaoke/use\_cases/accounts/list\_pending\_reset\_requests\_use\_case.py    |       17 |        1 |     94% |        28 |
| application/karaoke/use\_cases/accounts/request\_password\_reset\_use\_case.py          |       30 |        1 |     97% |        44 |
| application/karaoke/use\_cases/events/ban\_participant\_use\_case.py                    |       62 |        1 |     98% |        87 |
| application/karaoke/use\_cases/events/list\_open\_events\_use\_case.py                  |       25 |        1 |     96% |        34 |
| application/karaoke/use\_cases/events/override\_placement\_use\_case.py                 |       28 |        1 |     96% |        43 |
| application/karaoke/use\_cases/events/update\_participation\_use\_case.py               |       50 |        1 |     98% |        79 |
| application/karaoke/use\_cases/playlist/answer\_duet\_use\_case.py                      |       30 |        2 |     93% |    27, 33 |
| application/karaoke/use\_cases/playlist/update\_song\_use\_case.py                      |       55 |        3 |     95% | 58-61, 96 |
| application/karaoke/use\_cases/playlist/withdraw\_songs\_if\_not\_singing\_use\_case.py |       18 |        1 |     94% |        29 |
| pykaraoke/composition/adapter\_factories.py                                             |       75 |        1 |     99% |       148 |
| pykaraoke/settings/prod.py                                                              |       14 |        1 |     93% |        17 |
| **TOTAL**                                                                               | **5132** |   **64** | **99%** |           |

326 files skipped due to complete coverage.


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/alopesmendes/pykaraoke/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/alopesmendes/pykaraoke/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/alopesmendes/pykaraoke/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/alopesmendes/pykaraoke/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2Falopesmendes%2Fpykaraoke%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/alopesmendes/pykaraoke/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.