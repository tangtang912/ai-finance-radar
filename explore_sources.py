from datetime import date,timedelta

import akshare as ak
import pandas

# 1. 列出候选函数
candidates = [f for f in dir(ak) if "stock" in f and ("tx" in f or "sina" in f or "daily" in f)]
print("候选函数：",candidates)

# 2. 腾讯日K
df_tx = ak.stock_zh_a_hist_tx(symbol="sh601138",start_date="20261001",end_date="20261101",adjust="")
print("腾讯列名",list(df_tx.columns))
print(df_tx.head(5))

# 3. 新浪日K
df_sina = ak.stock_zh_a_daily(symbol="sh601138",start_date="20261001",end_date="20261101",adjust="")
print("新浪列名",list(df_sina.columns))
print(df_sina.head(5))

# 4.巨潮相关函数
candidates = [ f for f in dir(ak) if "cninfo" in f or "notice" in f or "disclosure" in f ]
print("巨潮/公共相关候选：",candidates)

# 对每个候选看文档
for f in candidates:
    func = getattr(ak,f)
    print("="*20)
    print(f,"➡️",(func.__doc__ or"")[:100])

# 看完整文档（参数怎么填）
print(ak.stock_zh_a_disclosure_report_cninfo.__doc__)

# 只传 symbol，拉工业富联的全部公告（约 56 行）
df = ak.stock_zh_a_disclosure_report_cninfo(symbol="601138")
print("全部公告:", len(df), "行")
print(list(df.columns))

# 本地过滤：只留年报
年报 = df[df["公告标题"].str.contains("年报")]
print("年报公告:")
print(年报[["公告标题", "公告时间", "公告链接"]])

# 1.代码转换函数
def 转腾讯代码(code):
    """东财纯数字代码➡️腾讯sh/sz前缀代码"""
    if code.startswith("6"):     #6开头 = 上海交易所
        return "sh" + code
    else:                        #0/3 开头 = 深圳交易所
        return "sz" + code

print(转腾讯代码("601166"))
print(转腾讯代码("000001"))

# 任务 2：腾讯日K查询（带涨跌幅计算）
def 查腾讯日K(code,days=45):
    """查最近N天的腾讯日k，返回最新交易日摘要"""
    from datetime import date,timedelta

#计算日期范围（和stock_sever.py 的 _recent_range 同款逻辑）
    end = date.today().strftime("%Y-%m-%d")
    start = (date.today() - timedelta(days=days)).strftime("%Y-%m-%d")

# 调腾讯接口——注意symbol 传的是转码后的"sh601138"
    df = ak.stock_zh_a_hist_tx(symbol = 转腾讯代码(code),
                           start_date = start,end_date=end,adjust="")

    if df.empty:
        return "腾讯源无数据"

# 涨跌幅 = （今日收盘 - 昨天收盘）/ 昨日收盘 × 100
    df["涨跌幅"] = (df["close"] - df["close"].shift(1)) / df["close"].shift(1) * 100

    r = df.iloc[-1] # 最后一行 = 最新交易日
    return (f"{code} 最新交易日{r['date']}:收{r['close']},"
            f"涨跌幅{r['涨跌幅']:.2f}% (腾讯源)")

print(查腾讯日K("601138"))

import akshare as ak

df = ak.stock_zh_a_disclosure_report_cninfo(
    symbol="601138",
    category="年报",          # 只查年报
    start_date="20250101",    # ← 无横杠！YYYYMMDD
    end_date="20261129",
)
print("共", len(df), "条")
print(df[["公告标题", "公告时间", "公告链接"]].head(5))

# ============ 巨潮年报自动下载（起步版）============

def 下载年报PDF(code):
    """查巨潮 → 过滤正式年报 → 下载 PDF 到本地，返回（文件名, KB 大小）列表"""
    import requests
    import os

    # 第 0 段·拿 orgId：巨潮公开的股票列表（代码 → 内部机构ID）
    r0 = requests.get('http://www.cninfo.com.cn/new/data/szse_stock.json')
    代码表 = {x['code']: x['orgId'] for x in r0.json()['stockList']}
    org_id = 代码表[code]        # 601138 → 对应的机构ID

    # 第 1 段·查询：stock 参数必须"代码,机构ID"双段（只传代码会被忽略，返回全市场！）
    payload = {
        'pageNum': '1', 'pageSize': '30', 'column': 'szse', 'tabName': 'fulltext',
        'plate': '', 'stock': f'{code},{org_id}', 'searchkey': '', 'secid': '',
        'category': 'category_ndbg_szsh',        # 年度报告分类代码
        'trade': '', 'seDate': '2025-01-01~2026-11-29',
        'sortName': '', 'sortType': '', 'isHLtitle': 'true',
    }
    r = requests.post('http://www.cninfo.com.cn/new/hisAnnouncement/query', data=payload)
    公告列表 = r.json()['announcements']

    # 第 2 段·过滤：只要正式年报全文，剔除"摘要"和"更正"版本
    年报 = [x for x in 公告列表
           if '年度报告' in x['announcementTitle']
           and '摘要' not in x['announcementTitle']
           and '更正' not in x['announcementTitle']]

    # 第 3 段·下载：拼直链 + 写文件（wb = 二进制模式，PDF 不是文本）
    os.makedirs('年报PDF', exist_ok=True)   # 建文件夹（已存在就跳过）
    下载结果 = []
    for 公告 in 年报:
        pdf_url = 'http://static.cninfo.com.cn/' + 公告['adjunctUrl']
        文件名 = os.path.join('年报PDF', 公告['announcementTitle'] + '.pdf')
        r2 = requests.get(pdf_url)
        with open(文件名, 'wb') as f:
            f.write(r2.content)
        下载结果.append((公告['announcementTitle'], len(r2.content) // 1024))

    return 下载结果


print(下载年报PDF("601138"))
