"""Generate WeChat usage manual (Word), chunk + embed, upsert into Qdrant RAG."""

from __future__ import annotations

import hashlib
import os
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor
from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
DOCS_DIR = ROOT / "docs"
DOCX_PATH = DOCS_DIR / "微信使用手册.docx"
COLLECTION = "wechat_manual"
EMBED_MODEL = "text-embedding-3-small"
VECTOR_SIZE = 1536
CHUNK_SIZE = 500
CHUNK_OVERLAP = 80

QDRANT_HOST = os.getenv("QDRANT_HOST", "192.168.184.144")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "langgraph")

# Chapter-structured manual for Word + RAG chunks
CHAPTERS: list[tuple[str, str]] = [
    (
        "前言",
        "本手册面向微信（WeChat）新手与进阶用户，系统介绍账号注册、好友管理、即时通讯、"
        "朋友圈、公众号与小程序、微信支付、隐私安全及常见问题排查。\n"
        "微信是腾讯推出的超级应用，集即时通讯、社交、支付、生活服务于一体。"
        "建议在官方应用商店下载安装，并保持版本更新，以获得最新功能与安全修复。\n"
        "阅读建议：先完成「注册与登录」「添加好友与聊天」两章，再按需学习支付与隐私设置。",
    ),
    (
        "第一章 下载、注册与登录",
        "1.1 下载安装\n"
        "Android：在应用商店或官网下载「微信」官方包并安装。\n"
        "iOS：在 App Store 搜索「微信」并安装。\n"
        "Windows / Mac：可在电脑端官网下载微信电脑版，用于办公与文件传输。\n\n"
        "1.2 注册账号\n"
        "打开微信 → 点击「注册」→ 选择国家/地区 → 输入手机号 → 获取短信验证码 → "
        "设置密码与昵称 → 按提示完成实名相关信息（部分地区要求护照等证件核验）。\n"
        "一个手机号通常只能绑定一个微信账号。请妥善保管密码与绑定手机。\n\n"
        "1.3 登录方式\n"
        "支持：手机号+密码、微信号+密码、短信验证码登录；在已登录手机上可用「扫一扫」"
        "为电脑版或另一台设备扫码登录。\n"
        "若提示异常登录，按短信或界面指引进行安全验证后再进入。\n\n"
        "1.4 找回与换绑\n"
        "忘记密码：登录页选择「找回密码」，通过绑定手机验证后重置。\n"
        "更换手机号：我 → 设置 → 账号与安全 → 手机号，按流程验证后换绑。",
    ),
    (
        "第二章 个人资料与主界面",
        "2.1 四大底部导航\n"
        "微信：会话列表，显示最近聊天与未读数。\n"
        "通讯录：好友、群聊、标签、公众号入口。\n"
        "发现：朋友圈、扫一扫、小程序、搜一搜等。\n"
        "我：个人信息、钱包/服务、收藏、设置。\n\n"
        "2.2 修改个人资料\n"
        "我 → 头像旁个人信息：可修改头像、名字、微信号（微信号一般仅可改一次）、"
        "我的二维码、更多（性别、地区、个性签名等）。\n"
        "建议头像与昵称便于熟人识别；微信号设置后请牢记，便于他人搜索添加。\n\n"
        "2.3 二维码名片\n"
        "我 → 个人信息 → 我的二维码，可保存图片或展示给他人「扫一扫」添加好友。"
        "也可在「添加朋友」中选择「我的二维码」管理。",
    ),
    (
        "第三章 添加与管理好友",
        "3.1 添加好友的常用方式\n"
        "搜索手机号 / 微信号：通讯录 → 新的朋友 → 添加朋友，输入号码或微信号搜索。\n"
        "扫一扫：首页右上角「+」→ 扫一扫，扫描对方二维码。\n"
        "手机通讯录：添加朋友 → 手机联系人，匹配已注册微信的联系人（需授权通讯录）。\n"
        "群聊内添加：在群成员资料页发起好友申请（受对方隐私设置限制）。\n\n"
        "3.2 处理好友申请\n"
        "通讯录 → 新的朋友，查看申请列表；可「通过」或忽略。通过前可查看对方附言。\n\n"
        "3.3 备注、标签与星标\n"
        "进入好友资料 → 设置备注和标签：备注名仅自己可见；标签便于分组群发或筛选。\n"
        "可将重要联系人设为星标朋友，出现在通讯录顶部。\n\n"
        "3.4 删除与拉黑\n"
        "好友资料 → 删除：双方不再是好友，聊天记录本地仍可保留至清理。\n"
        "加入黑名单：对方无法再发消息或申请添加；可在设置 → 通讯录黑名单中移出。",
    ),
    (
        "第四章 聊天与通话",
        "4.1 发送消息类型\n"
        "文字：输入框输入后发送。\n"
        "语音：按住麦克风录音，松开发送；可上滑取消。\n"
        "图片/视频：聊天「+」→ 相册或拍摄。\n"
        "文件：聊天「+」→ 文件，适合文档、压缩包等。\n"
        "位置、名片、音乐、红包、转账等也在「+」面板中。\n\n"
        "4.2 消息操作\n"
        "长按消息可：复制、转发、收藏、删除、多选、引用、翻译（部分版本）。\n"
        "发送后约两分钟内可「撤回」；撤回后对方可能看到撤回提示。\n\n"
        "4.3 群聊\n"
        "微信 → 右上角「+」→ 发起群聊，勾选成员创建。\n"
        "群聊支持改群名、群公告、群二维码、禁言管理（群主/管理员）、"
        "消息免打扰、保存到通讯录等。\n"
        "群人数上限视版本与类型而定，常见会话群可达数百人规模。\n\n"
        "4.4 语音与视频通话\n"
        "单聊：聊天右上角「…」或面板中选择语音通话 / 视频通话。\n"
        "群聊：可发起多人通话（支持人数受版本限制）。\n"
        "通话需网络畅通；弱网时可优先语音以降低卡顿。\n\n"
        "4.5 电脑端与文件助手\n"
        "手机扫码登录电脑微信后，可在「文件传输助手」在手机与电脑间互传文件、图片。",
    ),
    (
        "第五章 朋友圈",
        "5.1 进入与浏览\n"
        "发现 → 朋友圈。可下拉刷新；点击头像旁相机图标发布（或长按发纯文字，视版本而定）。\n\n"
        "5.2 发布动态\n"
        "选择图片或视频 → 填写文案 → 可添加位置、提醒谁看 → 设置可见范围后发表。\n"
        "可见范围常见选项：公开（好友可见）、私密、部分可见、不给谁看。\n\n"
        "5.3 互动\n"
        "好友可点赞、评论；你可回复评论。评论与点赞的通知可在朋友圈或消息入口查看。\n\n"
        "5.4 隐私相关\n"
        "我 → 设置 → 朋友圈：可设置「允许朋友查看朋友圈的范围」（三天/一个月/半年等）、"
        "是否允许陌生人查看十条朋友圈、是否通过朋友圈添加我等。\n"
        "对单个好友可在其资料页设置「不让他看我」或「不看他」。",
    ),
    (
        "第六章 公众号、小程序与搜一搜",
        "6.1 公众号\n"
        "通讯录 → 公众号，或搜一搜/添加朋友中搜索公众号名称。\n"
        "关注后可在会话列表或公众号列表阅读推送文章，可留言、分享到聊天或朋友圈。\n"
        "取消关注：进入公众号资料页操作即可。\n\n"
        "6.2 小程序\n"
        "发现 → 小程序，或聊天中打开好友分享的小程序卡片，或扫小程序码。\n"
        "小程序无需单独安装，覆盖点餐、出行、政务、电商、工具等场景。\n"
        "最近使用的小程序可在下拉或小程序入口快速找回；可删除不需要的记录。\n\n"
        "6.3 搜一搜与扫一扫\n"
        "搜一搜：搜索联系人、群、公众号、文章、小程序、百科等。\n"
        "扫一扫：加好友、识别商品条码、打开小程序、翻译、抽取文档等（功能随版本更新）。",
    ),
    (
        "第七章 微信支付与服务",
        "7.1 开通钱包\n"
        "我 → 服务（或钱包）→ 按提示完成实名认证并绑定银行卡，设置支付密码。\n"
        "支付密码与登录密码不同，请勿泄露；可开启指纹/面容支付（视机型支持）。\n\n"
        "7.2 转账与红包\n"
        "聊天「+」→ 转账：输入金额与备注，确认支付；对方需确认收款，逾期可能退回。\n"
        "红包：普通红包或拼手气群红包，注意金额与个数规则。\n\n"
        "7.3 收付款与线下支付\n"
        "我 → 服务 → 收付款 / 钱：展示付款码或收款码；商户扫码或你扫商户码完成支付。\n"
        "付款码界面注意遮挡，勿向陌生人出示长时间有效码。\n\n"
        "7.4 账单与零钱\n"
        "服务 → 钱包 → 账单：按时间查看收支；零钱可提现到银行卡（可能有额度与手续费规则）。\n\n"
        "7.5 生活服务\n"
        "服务页常见入口：手机充值、生活缴费、交通出行、医疗健康、城市服务等，"
        "以当前客户端实际展示为准。",
    ),
    (
        "第八章 隐私、安全与通知",
        "8.1 账号安全\n"
        "我 → 设置 → 账号与安全：查看手机号、微信密码、声纹锁、登录设备管理、"
        "应急联系人等。发现异常设备请立即退出并改密。\n\n"
        "8.2 隐私设置要点\n"
        "设置 → 隐私：加我为好友的方式、朋友圈权限、通讯录黑名单、"
        "是否显示「拍了拍」等。建议关闭不必要的被搜索方式，降低骚扰。\n\n"
        "8.3 防诈骗提示\n"
        "勿轻信陌生人转账、中奖、客服索要验证码；不随意点击不明链接与木马文件。"
        "官方不会索要支付密码。遇可疑情况可通过「微信安全中心」举报。\n\n"
        "8.4 消息通知\n"
        "设置 → 新消息提醒：可开关通知显示消息详情、声音、振动；"
        "对单个会话可开「消息免打扰」或「置顶聊天」。\n\n"
        "8.5 存储与备份\n"
        "设置 → 聊天：可清理缓存、管理聊天记录、聊天记录迁移（换机常用）。"
        "重要文件建议另存云盘或电脑，避免仅依赖本地缓存。",
    ),
    (
        "第九章 常见问题与技巧",
        "Q1：收不到验证码？\n"
        "检查信号与短信拦截；确认手机号正确；稍后重试或换时段获取。\n\n"
        "Q2：好友搜不到我？\n"
        "检查隐私中「加我为好友」是否关闭了手机号/微信号搜索；确认对方输入正确。\n\n"
        "Q3：视频通话卡顿？\n"
        "切换 Wi-Fi/移动网络；关闭后台占网应用；优先语音通话。\n\n"
        "Q4：误删聊天记录？\n"
        "本地删除后一般无法由微信官方恢复；若有聊天记录迁移备份或手机系统备份可尝试恢复。\n\n"
        "实用技巧\n"
        "- 长按会话可标为未读、免打扰、删除。\n"
        "- 「浮窗」可将聊天或文章挂起，方便多任务。\n"
        "- 收藏夹可保存重要消息、链接、文件，我 → 收藏 中查看。\n"
        "- 定期更新微信，并在设置中查看「帮助与反馈」获取官方说明。\n\n"
        "附录：版本说明\n"
        "界面文案与菜单位置可能随客户端版本、操作系统略有差异。"
        "若与本手册不一致，以当前微信界面及官方帮助中心为准。",
    ),
]


def build_docx(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()

    style = doc.styles["Normal"]
    style.font.name = "微软雅黑"
    style.font.size = Pt(11)

    title = doc.add_heading("微信使用手册", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    sub = doc.add_paragraph("面向新手与日常用户的功能指南（RAG 知识库版）")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in sub.runs:
        run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
        run.font.size = Pt(10)

    meta = doc.add_paragraph("文档类型：用户手册  |  适用客户端：微信移动端 / 电脑端（功能以实际版本为准）")
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph("")

    for chapter_title, body in CHAPTERS:
        doc.add_heading(chapter_title, level=1)
        for block in body.split("\n"):
            if not block.strip():
                doc.add_paragraph("")
                continue
            p = doc.add_paragraph(block.strip())
            p.paragraph_format.space_after = Pt(6)

    doc.save(path)
    print(f"Word saved: {path}")


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = text.strip()
    if len(text) <= size:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunks.append(text[start:end])
        if end >= len(text):
            break
        start = max(0, end - overlap)
    return chunks


def embed_texts(client: OpenAI, texts: list[str]) -> list[list[float]]:
    vectors: list[list[float]] = []
    batch = 16
    for i in range(0, len(texts), batch):
        part = texts[i : i + batch]
        resp = client.embeddings.create(model=EMBED_MODEL, input=part)
        # API returns data sorted by index
        ordered = sorted(resp.data, key=lambda x: x.index)
        vectors.extend([d.embedding for d in ordered])
    return vectors


def ensure_collection(qdrant: QdrantClient, name: str) -> None:
    names = {c.name for c in qdrant.get_collections().collections}
    if name in names:
        print(f"Collection exists, recreating: {name}")
        qdrant.delete_collection(name)
    qdrant.create_collection(
        collection_name=name,
        vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
    )
    print(f"Collection ready: {name} dim={VECTOR_SIZE}")


def upsert_manual(qdrant: QdrantClient, openai_client: OpenAI) -> int:
    records: list[dict] = []
    for chapter_title, body in CHAPTERS:
        full = f"{chapter_title}\n{body}"
        for idx, chunk in enumerate(chunk_text(full)):
            records.append(
                {
                    "chapter": chapter_title,
                    "chunk_index": idx,
                    "text": chunk,
                    "source": "微信使用手册.docx",
                }
            )

    texts = [r["text"] for r in records]
    vectors = embed_texts(openai_client, texts)
    assert len(vectors) == len(records)

    points: list[PointStruct] = []
    for rec, vec in zip(records, vectors):
        uid = uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"{rec['chapter']}::{rec['chunk_index']}::{hashlib.md5(rec['text'].encode()).hexdigest()}",
        )
        points.append(
            PointStruct(
                id=str(uid),
                vector=vec,
                payload={
                    "chapter": rec["chapter"],
                    "chunk_index": rec["chunk_index"],
                    "text": rec["text"],
                    "source": rec["source"],
                    "doc_type": "wechat_manual",
                },
            )
        )

    qdrant.upsert(collection_name=COLLECTION, points=points)
    return len(points)


def smoke_search(qdrant: QdrantClient, openai_client: OpenAI, query: str, limit: int = 3) -> None:
    vec = embed_texts(openai_client, [query])[0]
    result = qdrant.query_points(
        collection_name=COLLECTION,
        query=vec,
        limit=limit,
        with_payload=True,
    )
    print(f"\nSearch smoke test: {query!r}")
    for i, hit in enumerate(result.points, 1):
        chapter = (hit.payload or {}).get("chapter", "")
        preview = ((hit.payload or {}).get("text") or "")[:80].replace("\n", " ")
        print(f"  {i}. score={hit.score:.4f} chapter={chapter} | {preview}...")


def main() -> int:
    load_dotenv(BACKEND / ".env")
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY missing in backend/.env", file=sys.stderr)
        return 1

    build_docx(DOCX_PATH)

    openai_client = OpenAI(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL") or None,
    )
    qdrant = QdrantClient(
        host=QDRANT_HOST,
        port=QDRANT_PORT,
        api_key=QDRANT_API_KEY,
        https=False,
        timeout=30,
    )

    ensure_collection(qdrant, COLLECTION)
    n = upsert_manual(qdrant, openai_client)
    print(f"Upserted {n} chunks into Qdrant collection '{COLLECTION}'")

    info = qdrant.get_collection(COLLECTION)
    print(f"Collection points: {info.points_count}")

    smoke_search(qdrant, openai_client, "如何开通微信支付并绑定银行卡")
    smoke_search(qdrant, openai_client, "朋友圈怎么设置三天可见")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
