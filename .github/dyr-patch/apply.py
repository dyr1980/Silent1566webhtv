#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dyr1980/Silent1566webhtv 自定义补丁（幂等、全量原子写入）

作用：每次把原作者 Silent1566/webhtv 的全部文件覆盖过来之后，把下面三类改动自动恢复：
  1) 自动更新 / 项目主页地址 -> dyr1980/Silent1566webhtv（含 beta 的 CNB 兜底）
  2) 默认图标 -> 第二个（原版白底水晶立方体 ic_launcher_history），并清掉启动页/通知栏/快捷方式里的旧图残留
  3) 去掉启动画面：HomeActivity 主题 Theme.Splash -> Theme.App，点开图标直接进主界面

由 .github/workflows/dyr-custom-patch.yml 在 push 后自动执行；也可本地 `python3 .github/dyr-patch/apply.py`。
硬改动（更新地址、默认图标）任一锚点找不到 -> 整体不写并报错，转《方案二-手动修改清单.md》。
软改动（启动页/通知栏/快捷方式外观清理）找不到锚点只警告跳过，不阻塞核心补丁。
"""
import base64
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
OLD_REPO = "Silent1566/webhtv"
NEW_REPO = "dyr1980/Silent1566webhtv"
NEW_GH = "https://github.com/" + NEW_REPO

# ---------------------------------------------------------------- 常量内容
CUBE_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAgAAAAIACAMAAADDpiTIAAADAFBMVEX+/v4naq1nrfP+6bGP4emi+uRL9Mr+4I8AAAAt1Kr+0Vky"
    "dK+ZuNj73Y1mq85NhrhaoObU0LCI2eijpHv+2HYxhbJutvFEfLFpl8ZRlszY5PBG6sXH2OpquM7///+c9OL///+Fq9Axt7EsyKr/"
    "//97x+wtp693x9Utl7BKi8uR593////j7PRapcc747mnwt2zyuL///+F2Nd0laf///9LlL3TyJRE2MSTpZ290eaytpmhvtvn27FB"
    "y8GRqK/IybD///9ji6ZXneKruK9A6L49gcVt9tS8wq8+xMCBnKWAzu05fcF+0NT0y1yMnZCjrZuesK+L+d1Le55agpjBvpfgz5Nv"
    "jJB3kY/EtG/bwGbnxWEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAARlgRPAAABAHRSTlP+////"
    "/////wD///////////////////////////8L/03////O////////rf//////Lv//bv//////////////jP//////////////////"
    "////////////////AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAvM5fQQAAGDtJREFUeNrtnVlD29iyhSVsYYOMFTiH2IZgMJAQHGhmwpQAye3O2J2+"
    "3efc6f//kGs7gXhYsqa9Nexa6y15Q/W5Vu3SrpJVjayjjdNX29vbFpUj9QLy6nTjKHo0rYixv2Pg8w3CXUQKQgPQ7v3u+XyLoV4u"
    "aCsGoH3KX36xMsFpWx0A7Q3+9ouYB0KlAStE+PnjL2oa2EgOAHN/wRFoJwPgiOE3PAtMBaBN7zehFmjHBKB9yodnhqadCCxmfwk+"
    "cBQdgA0+NpO0EREAur+USsBi+pdtAxbTv2wbsBh/2QRYjL9sAiYB4Onf5I5AMAD8/cvKARbjL5uAMQCO+IRM19E0ABh/cQSMANBm"
    "/0eAttu+ALD/K0Kv/ADgAVDgYdBiASC7DLBYAMguA34CcMfnIkd3kwC0+VQkqT0BAE8AMk8CFlvAMrUxCgArQKl1oMUWgOwUYDEB"
    "yE4BFisA2SngOwBMAGIPAhabwGJ19AgAewByU4DFJqBctX8AwBJQcBlo0QFke4BFB5DtARa7gIJ1OgCADiDZAyw6gGwPsNgFkqyj"
    "HgAsAUQXARZLANlFgFXlU5CsqsUaUHYVaLEGlF0FWht8CJK1YfEQIPsYYPEQIPsYQACkA8DrgKK1TQCkA0BRFEVRFEVRFEVRFEVR"
    "FEVRFEVRFEVRFEVRFEVRFEVRFEVRFEVRFEVRFEVRBdHes2d7fApitdK0e2qu8EnI/PXX7B+qMQsI1IFrP8o95PMQpmdD4e+r8YzP"
    "RJL5t+wJsRSQY/4dG6rDUkCc+Y/KPeDTMV6Hnm/8ewR4rAYNr/2aU8I/QKDJatBgdRoB8e8R0OjwORmqmhcY/u8+UOOzMrH2Q9nf"
    "3XyB/rfJatA0XTYbINAvXq9ubb4EWaDRvOQzM0grdZT9X75ZnZ2dm9vaXEY+0GFjyJzabxeEf/nN69nZPgBzc5ubyAd2WQ0abf6D"
    "8H8HoIcASwFjT/51D4R2kP2HAOj5wEuAgFdnV6Dw2R+UeMsff/z8fwLQQ+AFKAXsFn2g0Cf/Ogr/5s/wDwHg4wN2nV2Bouqwg2q/"
    "F4/ZfxwAHx9wO4d8lkU0/xoy/9Zo+EcBGPgAKgVqLAUKd/KvNUH4z9a6//nbNAD8EGjW2BUokvYO6uiHvHbsOM76KAJzE9p8iRpD"
    "9QNeFymMLqH5t47XnYHWf/ttGgB9BGApwO5wUbI/Mv+znbLzqCEEEAC+pQB9oADhPwDmb/fM3xnRow/MYW0hH7CbB0Qg5+b/DJ78"
    "z8bCP1QKzPlpaxl2BThKluujXwe99D17MP8xBAY+MOevTYRAo8MjYW6z/zUyf28Nhv87AlMB8CsFrukDucz+l8j8l/d9wz9AYCoA"
    "/VIA+UDzkj6Qv+wPX/oC8x/Tf8wFILDs8u5wAX7+6OTvesdOoGZnfwlAYNOFXQEmgRzpGtV+y2uOEwaA2QAbmJuDbwkb13zuecn+"
    "HrrcPd38RwCYXQ1CAJYCHn0gF4Lh98qOEx6AYAS2UF/I9vj0Mxec9A1j/qMAhCkF4EQxI5Bt9oejPWuOEx2AYARgKWDTBzLs/LgJ"
    "zH8SgGAfgKWAy75QRkc/1PixW13HiQtA3FKgySNhFuaPfo0+bf/QAIQoBRACLkuBtAXXfCzvlB0nIQCBCGzBUoDLRVLVJRr1c9e6"
    "644CAIJ9AI4RsSuQXu0H13zsH8cIPwRgdjbgBQGeKHa5Zyyd8KN3/vZZjOzvD0CwD8BSoMGJ4hTMH2b/ne66oxSA2dVfYvkASwG9"
    "OkR7Huy147jh9wcgEIGtzRdws8Qho6Sv74cmfe39uNk/AICYpYDHO2O6zB8uefJ2uo6jCYDZ1SAEXsDlIrw+rkPXqPZfXjt2HH0A"
    "BJcCPpsleFcgFfN3176uO3oBCPQBjABLAcWNnw6677u/kzj8IQAIcR7ApQAnyfSa/8Swjy4AwiDAUkCjanrMPwIAPR+IVwpwuYgC"
    "84f3ffd3HCdNAELcFuFyES0nfzzpu7bupA1AGB/gchH1Rz8469V1nPQBiFkK2DwSJsj+cNbrq+NkA0CIIyG8M0YfiJn9kam2dtad"
    "7AAIcVsETpLRB6If/a6x+XcdJ1MA4pYC3CwRSXuH+s0/JgBh7g7DPWOHvDkavvEH13zsHztOHgCIWwrU2RpMYv5nqs0/AQBh7g6z"
    "FIib/Q/gpK+m8McFIMyFIfSOiMsGA49+eM1H13HyBUDcMSK+JZxe+9fhpK++8CcAIMwYESwFeB7wzf7Q/JeP1518AhB3uUiNPgB1"
    "AAf917SGPyEAgctF8BgR7w6j2r+Fwt/SHP7EAAQjAEuBFs8DY+YPJ32Xu46TewACuwJbcK0Ax4iGBSd93WPHKQIAMZeLcKL4UTX4"
    "fHYcpygAxNwz5vLC0MD8k+z4ygsAMbsCnCi2LPhFb6+bVvxVARCiFICbJaTvGavDPQ/HqYVfIQAhJoqhD9Qln/wb8OTfdZxCAhBz"
    "uUhDaldgBQ5673fXncICEFQKbMFSwPUkHglX4KxX6zjVn79yAOJulpDXFUCzXvbZTtrhVw9AzLvDnqyuwLUHh31Szv56AAjeLOGz"
    "XETO9fFLmP3rxxmEXwsAYTZLwIniSyHmj9d8dB3HGACCfQAvFxFQCqzUdm1tk775ASBuKbBr+kTxM59J33XHNADCLJmS9zUi2Pev"
    "72QXfp0A9I6Ev8TxAYMJQFf+WmtlxzEUgHjLRQy+NHjoTn7Rves45gIQqxRoHJr74n8C9mPHMRuAQB+Ym/SBmhwAsqz+0gIgqDss"
    "GgDzLSDIB9BpUBIAGXaAUgTA1wfwhjlZANiuucfAAB/AHWFxABjbCApAADeCRAIwKAXWjQdgtBTArWCpANh2y6yXQUFvCfG9EMkA"
    "2O7+cdl4AH74gJ/5iwYg7le/CgZAH4GtF+7UByECADg675lwJSywEoDZ/6+/ZQHg1pfgREirWzYbgNXX6OTf+Pv3f7jCACiXd1zz"
    "roUHhX8V3gH463/n5wUCUC6vuYYNhgRmfzgY8o/5eaEAlJf24WjY13UTAVh9A6cD//h9Xi4APQRaeDjUPABew/D/1/fwywWghwBs"
    "iZytmwXAKqr97L//b35ePAD9ahC+IzIJAHjy/+t/5ucJgH8p4H41BYA37hTzJwB9ApbgjjB33QQAVtFx1/7v30fiLxyAHgI7cFPM"
    "2XrRAViFbf/783/OzxOA0SSwtlzARZGxTv7e1cICAShPIrCPV8UWF4DXcGv8xcJChQCUgZZ2YClwdlxMAF7D7P/pfKFSIQAQgL4P"
    "tIqyLj4w/PDKz0kv+1cIgB8AAwS8tD4XpBOAVfjNEO9q8PMnAP4A9H1gP/+fjAkK/0cU/sbFQ/gJwBQABgggHzj7WhQA3rxE2b8X"
    "/sf4E4BpAPQQgKWAp2OUMG3zJwBhACgvPa8vp1MKpGT+386Hw08AggDoJ4H9PH46Nkgf4SbIi3+Nhp8ABAPg5wPLin1ArfnD7P/p"
    "ajz8BCAMAD0E6vqPhCrNH2b/+4vJ8BOAcACUy35Hwm7+AFjFy/8uzisVAhAbgL4PwLvDykoBZSd/dOejgbI/AYgCQN8HWni1XJ4A"
    "eIPe+rkn33zCTwAiANC/MISGSLyd47wA8HoTnlkvfMNPACIB4FMK2Gc75TwAsPoRDvtcnE+JPwGIBoBPKWCv7WQPwJtNFP6Tq2nh"
    "JwBRARgcCZHNJvaBpNn/oxs1+xOAWACUy8/3YZM14ZEw6Vs/9M7C5+hHAJIB0CsFoA/sJ9owlGjW6wXM/sHhJwDxAOiVAtAHkiyZ"
    "SjDoDY9+91cLFQKgC4B+KQDvWe7EHipXet/X9b6FCj8BiA2A3xiRF/dIqHLSt3ERMvwEIAEAfqVAK54PqFvz4Z6ch44/AUgCQHlp"
    "B/pArCVTceKPv/oVIfwEIBkA/WrQVTRGpGjYx72KEn4CkBSAfikAV47u6AYAmr99ES38BCA5AH6bJVpdnQDgPQ9e1PATABUAlMvP"
    "8crRdV0ArOINj+fR408AlADQKwXwylE9AEDzt0evexOAVAHw2Sxhe1/VA4DN/yRW+AmAKgD6EwR4s0RXLQCvffY8xAs/AVAHwKAr"
    "kGC5SII1H975Qtz4EwCFAPQniuFmiboqAOBt/8ZV/PATAKUA9H0AXh8P0xUIMeyD13ycJwg/AVAMgO9ykeCVo4HZHy62P0kWfgKg"
    "HIDBXQHk00FdgYD4w0Fv7+rfCeNPANQD4LtZYvoLguiTvo2LpD9/AqAFgIEPQASmvSiOevRzPykIPwHQA4DvZon94+gA+O55qFQI"
    "QG4B6CUBNFFsn/lOFEcK//23czXxJwC6ABiUAsuwFOiGBwBP+noXqsJPADQCEHGiGF74exlp0pcA5AyASKVAzCVPBCDXAPT3Docs"
    "BUJN+tr3F/9WGX4CoBsA/yPh+CTZxKQvyv5/nKsNPwHQD4BfKbC8P/pNsrFZL3jyv1IdfgKQBgD9i6OwFBhZLhIi+6sPPwFIB4D+"
    "V+mWA3xgaNAbHv1OFnTEnwCkBEC57HMk/FoeBcDn6HdyVdEjAlBOTfWpE8VTJ321ZH8CkDIAPkumlr8vF4m55IkAFAiAcvk5/kDt"
    "cbcPgM+kb6g9DwSgGAD4TRSfHa8rmPQlAAUAwGe5iL22CW+SXekNPwFIH4DBZgk42jMR/saF7vATgCwA8CsFJrN/pUIAjASgXMY+"
    "MLrkqVIhAMYC4LNZYnjao0IATAbAb8nUw0ddKxUCYDgA/VIAxz8V8ycA2QNQLqNv1d+fL1QIgBAAJkuBxr8W0ow/AcgYgP5EcfI1"
    "HwSguACUlz4/+Rn/25TDTwCyzwBPnw4BsFgqEQBJACw9fzozMwpAyggQgGzD34v/BAAlAiCjEfR5EH4AQJoIEIAMzX9mxg+A9BAg"
    "AJlmf38A0kKAAGQdfl8ASgTA1Ashn58Phd8fgFQQIADZHP3CAZACAgQg0+wfCIB2BAhA1uEPAqBEAIwBYNz8wwGgFwECkKH5hwVA"
    "JwIEIOvwhwKgRAAKDsDS8+czMwkA0IYAAUgp/jMzCQEoEYDCAuCf/aMAoAcBApB1+CMAoAMBAqD9zt/zmRllAKhHgADoDv/TGaUA"
    "lAhAcQAIFf6oAChGgADojH+Y8EcHQCkCBCBD848NgEIECEDW4Y8HgDIECEA2R7/kAJQIQG4BCGv+yQBQgwAByDT7JwNABQIEINPs"
    "nxSA5AgQAMXx/xw1/AkBKBGAPAGwFD38SQFIiAAB0DLskyoAiRAgABmavzIAEiBAAJRtfIoZfjUAlAhAtgDEzP7qAIiLAAHIOvzK"
    "AIiHAAHI0PxVAxAHAQKgbM9DHgAoEYCUAVhaShp+tQBERoAAZJr9NQAQEQECoHrUM3sAIiFAALIOvw4ASgRAOwAqzF8fAOERIAAZ"
    "mr9OAMIiQAAyzf46ASgRAE0AJD/5pwNAKAQIQKbZXzMAIRAgAFmHXy8AJQKgFADV2V8/AEEIEAD1s345A2A6AgQg6/CnAECJACgA"
    "QFf40wBgCgIEQMuwT+4A8EWAAGgZ9skhAD4IEIBQtf/MjAEAlAhALAB0Zv90AUAIEICsw58qAJMIEIAMzT8LAEoEIDwAS/qOftkB"
    "MIYAAcg0+2cCwAgCBCDr8GcBwBACBCDOeufiA/CIAAHIOvxZAVAiAP4AfH46Yz4A3xEgAIrWfBQRgD4CBCC9t345BKBUIgATex7S"
    "jn+2AJQWCEC24c8agHETkAzAUhbhzxqAPgH/JADKpz0KBEBlYTgJSAUgs/DnAIARBIQCkF34cwHAEAIiAVjKMPw5AaDyUAoIBCDb"
    "8OcGgB9NIXEApN/4yS0AlUovCUgDoPU06/jnCYBeEvhDFgC2uztDAIYA+KNhywLAtn/dJQAP4b84GX4yQgCw7d0WAeiH/+rEtUUC"
    "0POBlngAFq4uGmOPxVwADsf/1B4CT0QDsHB+4Y0/k8ahsQCs1O0JZVcKZA/Awpj5f1d9z1gArGfe5N+bWSmQ/cugqwvwOLxnlsG6"
    "bDYm/2R3951AAHrZHz2LptHxt6y9Wsud/LO/tJ5IA2Dx2z3KhrUVy3StdHLiA1kCcPPhBGX/pvnhH1QCTS8PPpAhALdvQRpsNC8t"
    "KbrcdRECT2QAsPgW/QC8a0uSah5CINVSICMAbt4jC/Q6ljTV0XP49Z3hANzcIvNvCDH/MaEkYKfnA1kAsHiCEp8nMvz9arABSwFj"
    "Abh520A//wNLrjroibgtMwG4Rabn1i3ZQn0h2zUQgBsYfs8SrxX0YOxd0wBA5m943z/8W2KIQMskAN7DPFdj7B+6Auj52O9MAeAW"
    "hr/DuA93BdIvBdIC4AYVunZzhUEfLQWa6DF9KT4A0PxbNH9QCuzaqXYFUgHgLaz9DhhtXArArsC74gJwCztdtT2G2veuACLAfVJM"
    "ABZhr7tO85/6orhpp/WiWDMAuO/bPGSMp2vvwEupO6wXgPfo5984YPYP4QOoK+CqR0AnAB/u0YXPGmv/kG8JOwgB1XcF9AFwe4Ky"
    "f/2SkQ3tA4d1/aWALgAW36Ls3zxk9o/kAwfauwJ6ALj5E4Xfu2btH9kHrqEPtPINwPsTmr+61mANJoFWfgH48AmZf4dHv7i61tkV"
    "UA4AvO5tN68ZxyRHQvRMv7RyCMDNe/Tap8Hsn9gHXE0+oBaA9+i1j8vsr8QHXC2TZCoBuP0TTvryyo8iH2jpGCNSBwAc9nG9Go9+"
    "6lqDGiaKVQFw8/4TnPVi409pKVBXjoAiAD7gSV+av2odwOUirXfZAnD7Hpo/j346pHiiWAEAizT/ApcCiQHwWfNR58lfn+CSKTve"
    "kTApALdvbZp/BtWgMh9IBsAiNH/e99WvPVgKxOgOJwHg5gPa8dXo0PxTaQw1XRU+kAAAmP1dDvukVw2qWC4SG4Ab2Pb32PhJtRSA"
    "IxetFAC4eQ/HV2j+qXcF3ITXx+MB8MHjpG9eBMdJf32iE4DFEzjpy/ueGR0I3CTLRWIAgN762C5rvwyrQTv+3eHIAMBJX5t9v2zV"
    "iV0KRAQAmr9N889eu3a85SKRALiBB0/u+MpJVwAR8KtKAOCsF3d85UaxJorDA/AnXPDJd/55Og/grsA7FQDcwtdPHR798qUVtGfM"
    "/fIkKQA39xK/7FPIJPCsGe1IGAqAEzjsc8mffy6TAC4FduMD8JaTvgVDAO0Zc33uCgQC8OEe3fftMPvn2gfgZgn4giAAgEWY/evP"
    "mP3z7gNhJ4qnAnCDJ30PmP2L4APhJoqnAIAnfXnduzCtwU6Y5SL+AMAlTy5nvQpUChzUgyeK/QC4hZ/1q3PFX8F8AJUCX4ZLAQzA"
    "4p+o9m8y+5tRCgz7AALAz/x59CuiLjtTl4sAAOCSJ675KK6u8b7JdxgAaP52nWs+iqwO7AoMJsnGAICTvnaLV36KfiTE3yhujQFw"
    "8wGaPyd9DdCBz5Kpdz//dXv7Fr705bSHIT4Al0wN3SWE4d9l9jfnSNiBdzqnyPX4aRezSgG4WcJXjSb7vqbpsBk6CdD8zVQtnA+4"
    "Hk/+xiLQCETAbfC+r9FdATco+/Pkb3gpMM0HXO+QT8h4HfgSwDUfMrTXwfGn+YsR+lb9Lhs/oqrBsb6Qy9pPXDU4VAq4rP0klgKP"
    "X6Wr0fyFlgKDC0Nc8Ck5C6ys8NdPURRFURRFURRFURRFURRFURRFURRFURRFURRFURRFURRFURRFURRFURRFFUbbfASyw08AhAPw"
    "ig9Bsl4RAOkA3PEhSNadtcGHIFkb1hEfgmQdWW0+BMlqW1U+BMmqWlUeAyQfAnoAnPIxyNVpDwBWgZJrwB4ArAIl14A9AFgESC4B"
    "+gBs8EFI1cYAAHqAYAfoA0APEOwAAwDoAXIdYAAAPUCuAwwAoAfI1F31AQD2gkTq6BEApgCpJeADACwDhZaADwBUeTdYnLarwwAw"
    "BQhNAA8AMAUITQCPAPAgIPEIMARA9Y7PRFwPYAQAtgNFqT0BAK+GSdJpdRKANrtBYvSqDQCgCQg0gBEA2AwQ1gKYAIAnAWEngAkA"
    "2mwHCdB22xcAlgHCCoAJANgQNF9H1WkAsBCUVAAiAEiArPhPAsCOoMk6rQYDwBwg6PcPASABQuo/XwB4FpATfwwAO0IGarT/EwBA"
    "tX3HJ2aW7nD8/QBgIWB++RcAQPWINmBO+j+qRgeg2mZHwJTTf7saBwBeEjJDr9rTYjwVgF4lQB8wN/uHAaDaJgKFDv9Gu5oMAGaB"
    "Qoc/OLohAOgdCFgLFNH7j8LENhQA/RMB00Cxoh+Y+6MBMGCAeaAo0T9thw5reAAGFeEdE0Heff9uox0lppEA+F4QbJzevdreJgn5"
    "ivv29qu7042jyOH8f3KGsuawxYJRAAAAAElFTkSuQmCC"
)
CUBE_PNG_REL = "app/src/main/res/mipmap-xxxhdpi/ic_launcher_history.png"

SPLASH_CUBE = '''<?xml version="1.0" encoding="utf-8"?>
<!-- dyr1980 自定义：启动页居中的原版水晶立方体（透明底，来自项目自带 ic_launcher_history） -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="180dp"
    android:height="180dp"
    android:viewportWidth="512"
    android:viewportHeight="512">
    <path android:fillColor="#2DD4AA" android:pathData="M470.63,132.08l-32.68,73.34l-214.63,-126.83l32.68,-70.42z" />
    <path android:fillColor="#4CF5CB" android:pathData="M256,8.17l0,70.42l-32.68,-51.55z" />
    <path android:fillColor="#4CF5CB" android:pathData="M437.95,150.95l-181.95,170.41l-65.36,-137.73l65.36,-137.73z" />
    <path android:fillColor="#A3FBE5" android:pathData="M256,45.9l0,275.46l-214.63,-189.28l181.95,-105.05z" />
    <path android:fillColor="#68AEF4" android:pathData="M256,256l54.47,117.43l-54.47,130.4l-214.63,-123.92l69.68,-136.4z" />
    <path android:fillColor="#8FE1EA" android:pathData="M256,256l-214.63,123.91l0,-247.83z" />
    <path android:fillColor="#FFE08F" android:pathData="M470.63,379.91l-32.68,18.87l-41.4,-113.99z" />
    <path android:fillColor="#FFEAB2" android:pathData="M437.95,273.89l0,124.88l-181.95,105.05l0,-247.83z" />
    <path android:fillColor="#FFD159" android:pathData="M470.63,132.08l0,247.83l-32.68,-18.87l-21.79,-105.05l21.79,-105.05z" />
    <path android:fillColor="#FFE08F" android:pathData="M437.95,150.95l0,210.09l-181.95,-105.05z" />
    <path android:fillColor="#276AAD" android:pathData="M474.71,125.01L260.08,1.1c-2.53,-1.46 -5.64,-1.46 -8.17,0L37.29,125.01c-2.53,1.46 -4.09,4.16 -4.09,7.07v247.83c0,2.92 1.56,5.62 4.09,7.07l214.63,123.92c1.26,0.73 2.67,1.1 4.09,1.1s2.82,-0.37 4.09,-1.1L474.71,386.99c2.53,-1.46 4.09,-4.16 4.09,-7.07v-247.83C478.8,129.17 477.24,126.47 474.71,125.01z" />
</vector>
'''

STAT_CUBE = '''<?xml version="1.0" encoding="utf-8"?>
<!-- dyr1980 自定义：通知栏小图标（纯白立方体剪影，系统会自动着色） -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="512"
    android:viewportHeight="512">
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M474.71,125.01L260.08,1.1c-2.53,-1.46 -5.64,-1.46 -8.17,0L37.29,125.01c-2.53,1.46 -4.09,4.16 -4.09,7.07v247.83c0,2.92 1.56,5.62 4.09,7.07l214.63,123.92c1.26,0.73 2.67,1.1 4.09,1.1s2.82,-0.37 4.09,-1.1L474.71,386.99c2.53,-1.46 4.09,-4.16 4.09,-7.07v-247.83C478.8,129.17 477.24,126.47 474.71,125.01z" />
</vector>
'''

MOBILE_SPLASH_BG = '''<?xml version="1.0" encoding="utf-8"?>
<!-- dyr1980 自定义：手机启动页 = 深蓝底 + 居中水晶立方体 -->
<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
    <item>
        <shape android:shape="rectangle">
            <solid android:color="#09284E" />
        </shape>
    </item>
    <item
        android:drawable="@drawable/dyr_splash_cube"
        android:gravity="center" />
</layer-list>
'''

TV_SPLASH_BG = '''<?xml version="1.0" encoding="utf-8"?>
<!-- dyr1980 自定义：电视启动页 = 原背景色 + 居中大号水晶立方体 -->
<layer-list xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:drawable="@color/startup_background" />
    <item
        android:width="360dp"
        android:height="360dp"
        android:drawable="@drawable/dyr_splash_cube"
        android:gravity="center" />
</layer-list>
'''

NEW_FILES = {
    "app/src/main/res/drawable/dyr_splash_cube.xml": SPLASH_CUBE,
    "app/src/main/res/drawable/dyr_stat_cube.xml": STAT_CUBE,
}

# 更新地址全局替换（硬改动）：原仓库 owner/repo -> 自己的 owner/repo
URL_FILES = [
    "app/src/main/java/com/fongmi/android/tv/utils/Github.java",
    "app/src/main/java/com/fongmi/android/tv/utils/GithubProxy.java",
    "app/src/mobile/java/com/fongmi/android/tv/ui/fragment/SettingEnhanceFragment.java",
    "app/src/leanback/java/com/fongmi/android/tv/ui/activity/SettingEnhanceActivity.java",
    "app/src/test/java/com/fongmi/android/tv/utils/GithubTest.java",
    "app/src/test/java/com/fongmi/android/tv/utils/GithubProxyTest.java",
]

# 启动页/通知栏/快捷方式（软改动）
MOBILE_SPLASH_XML = "app/src/mobile/res/drawable/mobile_startup_window_background.xml"
TV_SPLASH_XML = "app/src/main/res/drawable/startup_window_background.xml"
STAT_REF_FILES = [
    "app/src/main/java/com/fongmi/android/tv/node/NodeNotify.java",
    "app/src/main/java/com/fongmi/android/tv/node/NodeService.java",
    "app/src/main/java/com/fongmi/android/tv/node/OriginNodeService.java",
]
LAB_SERVICE = "app/src/main/java/com/fongmi/android/tv/lab/LabRuntimeService.java"
MOBILE_HOME = "app/src/mobile/java/com/fongmi/android/tv/ui/activity/HomeActivity.java"

HARD = []
SOFT = []


class HardError(Exception):
    pass


_orig = {}
_cur = {}

def _load(rel, soft=False):
    if rel in _cur:
        return _cur[rel]
    p = ROOT / rel
    if not p.is_file():
        if soft:
            return None
        raise HardError("缺少文件: " + rel + "（上游可能改了目录结构）")
    txt = p.read_text(encoding="utf-8")
    _orig[rel] = txt
    _cur[rel] = txt
    return txt

def _set(rel, txt):
    _cur[rel] = txt

def hard_sub(rel, old, new, what):
    s = _load(rel)
    if new in s:
        return False
    if old not in s:
        raise HardError(rel + ": 找不到锚点 [" + what + "]: " + old[:90])
    _set(rel, s.replace(old, new))
    HARD.append(rel + " <- " + what)
    return True

def hard_re(rel, pattern, repl, what, done=None):
    s = _load(rel)
    if done is not None and done(s):
        return False
    n, cnt = re.subn(pattern, repl, s, flags=re.S)
    if cnt == 0:
        raise HardError(rel + ": 正则未命中 [" + what + "]: " + pattern[:90])
    _set(rel, n)
    HARD.append(rel + " <- " + what)
    return True

def soft_sub(rel, old, new, what):
    s = _load(rel, soft=True)
    if s is None:
        SOFT.append("跳过(缺文件) " + rel + " [" + what + "]")
        return
    if new in s:
        return
    if old not in s:
        SOFT.append("跳过(锚点变了) " + rel + " [" + what + "]")
        return
    _set(rel, s.replace(old, new))
    HARD.append(rel + " <- " + what)

def soft_replace_all(rel, old, new, what):
    s = _load(rel, soft=True)
    if s is None:
        SOFT.append("跳过(缺文件) " + rel + " [" + what + "]")
        return
    if old not in s:
        if new not in s:
            SOFT.append("跳过(锚点变了) " + rel + " [" + what + "]")
        return
    _set(rel, s.replace(old, new))
    HARD.append(rel + " <- " + what)

def soft_overwrite(rel, content, what):
    p = ROOT / rel
    if not p.is_file():
        SOFT.append("跳过(缺文件) " + rel + " [" + what + "]")
        return
    s = _load(rel, soft=True)
    if s == content:
        return
    _set(rel, content)
    HARD.append(rel + " <- " + what)


def patch_urls():
    for rel in URL_FILES:
        s = _load(rel)
        if OLD_REPO in s:
            _set(rel, s.replace(OLD_REPO, NEW_REPO))
            HARD.append(rel + " <- 仓库地址 " + NEW_REPO)
        elif NEW_REPO not in s:
            raise HardError(rel + ": 找不到 " + OLD_REPO + " 也找不到 " + NEW_REPO)

    # Github.java: 去掉原作者 CNB 兜底镜像，改为自家 update-channel（硬）
    rel = "app/src/main/java/com/fongmi/android/tv/utils/Github.java"
    s = _load(rel)
    m = re.search(r'(private static final String CNB_MANIFEST\s*=\s*)("[^"]*"|GITHUB_UPDATE_CHANNEL)\s*;', s)
    if not m:
        raise HardError(rel + ": 找不到 CNB_MANIFEST 常量定义")
    if m.group(2) != "GITHUB_UPDATE_CHANNEL":
        _set(rel, s[:m.start(2)] + "GITHUB_UPDATE_CHANNEL" + s[m.end(2):])
        HARD.append(rel + " <- CNB_MANIFEST = GITHUB_UPDATE_CHANNEL")

    # GithubTest.java: CNB 断言同步改成自家 update-channel 地址（硬）
    rel = "app/src/test/java/com/fongmi/android/tv/utils/GithubTest.java"
    old_cnb = "https://cnb.cool/fish2035/webhtv-release/-/git/raw/main/apk/mobile-arm64_v8a-beta.json"
    new_cnb = NEW_GH + "/releases/download/update-channel/mobile-arm64_v8a-beta.json"
    s = _load(rel)
    if old_cnb in s:
        _set(rel, s.replace(old_cnb, new_cnb))
        HARD.append(rel + " <- GithubTest CNB 断言")
    elif "cnb.cool/fish2035" in s:
        raise HardError(rel + ": 仍有 fish2035 CNB 地址但格式不认识，需手动处理")


def patch_icon_default():
    # 默认图标模式 -> ICON_HISTORY（硬）
    rel = "app/src/main/java/com/fongmi/android/tv/setting/AppBranding.java"
    hard_sub(rel,
             "return normalizeIconMode(Prefers.getInt(ICON_KEY, ICON_CURRENT));",
             "return normalizeIconMode(Prefers.getInt(ICON_KEY, ICON_HISTORY));",
             "默认图标改为 ICON_HISTORY")

    # 手机 Manifest：交换两个 alias 的 enabled 默认值（硬）
    def flip_alias(rel, alias, want_enabled, what):
        s = _load(rel)
        m = re.search(r'<activity-alias\b[^>]*android:name="\.ui\.activity\.' + alias + r'"[^>]*>', s, re.S)
        if not m:
            raise HardError(rel + ": 找不到 " + alias + " 的 activity-alias")
        block = m.group(0)
        want = 'android:enabled="%s"' % ("true" if want_enabled else "false")
        other = 'android:enabled="%s"' % ("false" if want_enabled else "true")
        if want in block:
            return
        if other not in block:
            raise HardError(rel + ": " + alias + " 的 enabled 状态不是预期值")
        newblock = block.replace(other, want)
        _set(rel, s[:m.start()] + newblock + s[m.end():])
        HARD.append(rel + " <- " + what)

    flip_alias("app/src/mobile/AndroidManifest.xml", "HomeActivityCurrent", False, "Current alias 默认禁用")
    flip_alias("app/src/mobile/AndroidManifest.xml", "HomeActivityHistory", True, "History alias 默认启用")
    flip_alias("app/src/leanback/AndroidManifest.xml", "HomeActivityCurrent", False, "Current alias 默认禁用")
    flip_alias("app/src/leanback/AndroidManifest.xml", "HomeActivityHistory", True, "History alias 默认启用")

    # 电视 application 级横幅 -> 原版横幅（硬）
    rel = "app/src/leanback/AndroidManifest.xml"
    hard_re(rel, r'<application\b[^>]*android:banner="@mipmap/ic_banner"[^>]*>',
            '<application android:banner="@drawable/ic_banner_history">',
            "application 横幅改为原版",
            done=lambda s: bool(re.search(r'<application\b[^>]*android:banner="@drawable/ic_banner_history"', s, re.S)))

    # 主 Manifest application 级 icon / roundIcon -> 原版水晶立方体（硬）
    rel = "app/src/main/AndroidManifest.xml"
    s = _load(rel)
    m = re.search(r'<application\b[^>]*>', s, re.S)
    if not m:
        raise HardError(rel + ": 找不到 <application> 标签")
    block = m.group(0)
    newblock = block.replace('android:icon="@mipmap/ic_launcher"', 'android:icon="@drawable/ic_launcher_history"')
    newblock = newblock.replace('android:roundIcon="@mipmap/ic_launcher_round"', 'android:roundIcon="@drawable/ic_launcher_history"')
    if newblock != block:
        _set(rel, s[:m.start()] + newblock + s[m.end():])
        HARD.append(rel + " <- application icon/roundIcon 改为原版")
    elif '@drawable/ic_launcher_history' not in block and '@mipmap/ic_launcher_history' not in block:
        raise HardError(rel + ": <application> 里既不是 ic_launcher 也不是 ic_launcher_history")



def patch_launcher_bitmap_icon():
    # 关键：清单里的桌面图标引用改成位图 PNG（@mipmap/ic_launcher_history）。
    # 矢量 @drawable/ic_launcher_history 在部分模拟器/桌面标签栏无法解码，会显示为空白；
    # PNG 与矢量同一张白底水晶立方体，只影响桌面入口图标读取，不改任何功能代码。
    for rel in ("app/src/main/AndroidManifest.xml", "app/src/mobile/AndroidManifest.xml", "app/src/leanback/AndroidManifest.xml"):
        s = _load(rel)
        if "@drawable/ic_launcher_history" in s:
            _set(rel, s.replace("@drawable/ic_launcher_history", "@mipmap/ic_launcher_history"))
            HARD.append(rel + " <- 桌面图标改用位图 @mipmap/ic_launcher_history")
        elif "@mipmap/ic_launcher_history" not in s:
            raise HardError(rel + ": 找不到原版图标引用 @" + "drawable/ic_launcher_history（或 mipmap 版）")

def patch_no_splash():
    # 去掉启动画面：HomeActivity 由 Theme.Splash 改为 Theme.App，点图标直接进主界面（硬）
    for rel in ("app/src/mobile/AndroidManifest.xml", "app/src/leanback/AndroidManifest.xml"):
        s = _load(rel)
        m = re.search(r'<activity\b[^>]*android:name="\.ui\.activity\.HomeActivity"[^>]*>', s, re.S)
        if not m:
            raise HardError(rel + ": 找不到 HomeActivity 的 <activity> 声明")
        block = m.group(0)
        if 'android:theme="@style/Theme.Splash"' in block:
            newblock = block.replace('android:theme="@style/Theme.Splash"', 'android:theme="@style/Theme.App"')
            _set(rel, s[:m.start()] + newblock + s[m.end():])
            HARD.append(rel + " <- 去掉启动页 Theme.Splash -> Theme.App")
        elif 'android:theme="@style/Theme.App"' not in block:
            raise HardError(rel + ": HomeActivity 的 theme 既不是 Theme.Splash 也不是 Theme.App，需手动确认")


def patch_icon_cleanup():
    # 图标契约测试里的横幅计数（软：只是单测断言，不跑全量单测可忽略）
    rel = "app/src/test/java/com/fongmi/android/tv/setting/AppBrandingContractTest.java"
    s = _load(rel, soft=True)
    if s is not None:
        old = 'assertEquals(2, countOccurrences(manifest, "android:banner=\\"@mipmap/ic_banner\\""));'
        new = 'assertEquals(1, countOccurrences(manifest, "android:banner=\\"@mipmap/ic_banner\\""));'
        if new not in s and old in s:
            _set(rel, s.replace(old, new))
            HARD.append(rel + " <- 横幅计数断言 2->1")
        elif new not in s:
            SOFT.append("跳过(锚点变了) " + rel + " [横幅计数断言]")

    # 启动页（软）
    soft_overwrite(MOBILE_SPLASH_XML, MOBILE_SPLASH_BG, "手机启动页换水晶立方体")
    soft_overwrite(TV_SPLASH_XML, TV_SPLASH_BG, "电视启动页换水晶立方体")

    # 通知栏小图标（软）
    for rel in STAT_REF_FILES:
        soft_replace_all(rel, "R.drawable.ic_launcher_foreground", "R.drawable.dyr_stat_cube", "通知小图标换立方体")
    soft_replace_all(LAB_SERVICE, "R.mipmap.ic_launcher", "R.drawable.dyr_stat_cube", "通知小图标换立方体")

    # 桌面“直播”快捷方式图标（软）
    soft_sub(MOBILE_HOME,
             "IconCompat.createWithResource(this, R.mipmap.ic_launcher)",
             "IconCompat.createWithResource(this, R.drawable.ic_launcher_history)",
             "快捷方式图标换原版")


def main():
    try:
        patch_urls()
        patch_icon_default()
        patch_launcher_bitmap_icon()
        patch_no_splash()
        patch_icon_cleanup()
    except HardError as e:
        print("::error title=自定义补丁失败::" + str(e))
        print("补丁失败，未写入任何文件：" + str(e))
        print("请改用《方案二-手动修改清单.md》，或按报错更新 .github/dyr-patch/apply.py")
        return 1

    written = []
    for rel, txt in _cur.items():
        if txt != _orig.get(rel):
            (ROOT / rel).write_text(txt, encoding="utf-8")
            written.append(rel)
    for rel, txt in NEW_FILES.items():
        p = ROOT / rel
        if not p.is_file() or p.read_text(encoding="utf-8") != txt:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt, encoding="utf-8")
            written.append(rel)

    png = ROOT / CUBE_PNG_REL
    data = base64.b64decode(CUBE_PNG_B64)
    if not png.is_file() or png.read_bytes() != data:
        png.parent.mkdir(parents=True, exist_ok=True)
        png.write_bytes(data)
        written.append(CUBE_PNG_REL)

    for w in SOFT:
        print("::warning title=自定义补丁提示::" + w)
    if not written:
        print("补丁已是最新，无需改动。")
        return 0
    print("已自动恢复 " + str(len(written)) + " 个文件：")
    for rel in written:
        print("  - " + rel)
    print("命中规则：")
    for h in HARD:
        print("  * " + h)
    return 0


if __name__ == "__main__":
    sys.exit(main())
