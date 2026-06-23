#!/usr/bin/env python3
# cli.py
"""
PersonOS 命令行入口。
手动输入的主通道：捕捉 Signal / Thought，结晶 Insight，查看碰撞与复盘。
"""
import argparse
import json
import sys
from datetime import datetime
from typing import Optional

from config import init_db, get_db
from ontology.models import (
    Signal, Thought, Insight, Concept, Audience, Content, Product, Source, DecisionLog
)
from actions.capture import capture_signal, capture_thought, crystallize_insight
from actions.review import weekly_review
from actions.produce import create_content, create_product
from functions.collisions import find_collisions
from functions.content import recommend_content_ideas
from functions.recommendations import recommend_output_action


# ─── 辅助 ─────────────────────────────────────────────


def _print_json(data):
    print(json.dumps(data, ensure_ascii=False, indent=2, default=str))


def _get_or_none(model, id_value: Optional[str]):
    if not id_value:
        return None
    db = get_db()
    try:
        return db.get(model, id_value)
    finally:
        db.close()


# ─── 子命令 ───────────────────────────────────────────


def cmd_init_db(_args):
    init_db()
    print("✅ 数据库初始化完成")


def cmd_capture_signal(args):
    result = capture_signal(
        content=args.content,
        url=args.url,
        source_name=args.source,
        tags=args.tags or [],
    )
    _print_json(result)


def cmd_capture_thought(args):
    result = capture_thought(
        content=args.content,
        trigger=args.trigger,
        type=args.type,
        energy=args.energy,
    )
    _print_json(result)


def cmd_crystallize(args):
    result = crystallize_insight(
        statement=args.statement,
        signal_ids=args.signal_ids or [],
        thought_ids=args.thought_ids or [],
        confidence=args.confidence,
        concept_names=args.concept_names or [],
    )
    _print_json(result)


def cmd_collisions(args):
    result = find_collisions(min_thought_energy=args.min_energy)
    _print_json(result)


def cmd_review(_args):
    result = weekly_review()
    _print_json(result)


def cmd_ideas(args):
    result = recommend_content_ideas(audience_id=args.audience_id)
    _print_json(result)


def cmd_recommend(args):
    result = recommend_output_action(args.insight_id)
    _print_json(result)


def cmd_create_content(args):
    result = create_content(
        title=args.title,
        format=args.format,
        platform=args.platform,
        insight_ids=args.insight_ids,
        audience_ids=args.audience_ids or [],
        body=args.body,
    )
    _print_json(result)


def cmd_create_product(args):
    result = create_product(
        name=args.name,
        type=args.type,
        description=args.description,
        insight_ids=args.insight_ids or [],
        audience_ids=args.audience_ids or [],
        revenue_model=args.revenue_model,
    )
    _print_json(result)


def cmd_add_source(args):
    db = get_db()
    try:
        source = Source(
            name=args.name,
            url=args.url,
            type=args.type or "manual",
            trust_level=args.trust_level,
            domain_tags=args.tags or [],
        )
        db.add(source)
        db.commit()
        _print_json({"source_id": source.id, "name": source.name})
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def cmd_add_concept(args):
    db = get_db()
    try:
        concept = Concept(
            name=args.name,
            definition=args.definition,
            my_understanding=args.my_understanding,
            maturity=args.maturity,
        )
        db.add(concept)
        db.commit()
        _print_json({"concept_id": concept.id, "name": concept.name})
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def cmd_add_audience(args):
    db = get_db()
    try:
        audience = Audience(
            segment=args.segment,
            pain_points=args.pain_points or [],
            desired_outcomes=args.desired_outcomes or [],
            platforms=args.platforms or [],
            estimated_size=args.estimated_size,
        )
        db.add(audience)
        db.commit()
        _print_json({"audience_id": audience.id, "segment": audience.segment})
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def cmd_add_decision(args):
    db = get_db()
    try:
        from datetime import datetime, timedelta
        decision = DecisionLog(
            decision=args.decision,
            context=args.context,
            tradeoffs=args.tradeoffs,
            related_goal=args.related_goal,
            energy_at_time=args.energy,
            review_due_at=datetime.utcnow() + timedelta(days=90),
        )
        db.add(decision)
        db.commit()
        _print_json({"decision_id": decision.id, "review_due_at": decision.review_due_at})
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def cmd_develop_thought(args):
    db = get_db()
    try:
        thought = db.get(Thought, args.thought_id)
        if not thought:
            print("Thought 不存在")
            sys.exit(1)
        thought.maturity = args.maturity
        thought.updated_at = datetime.utcnow()
        db.commit()
        _print_json({"thought_id": thought.id, "maturity": thought.maturity})
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def cmd_list(args):
    db = get_db()
    try:
        model_map = {
            "signals": Signal,
            "thoughts": Thought,
            "insights": Insight,
            "concepts": Concept,
            "audiences": Audience,
            "contents": Content,
            "products": Product,
            "sources": Source,
            "decisions": DecisionLog,
        }
        model = model_map.get(args.entity)
        if not model:
            print(f"未知实体：{args.entity}")
            sys.exit(1)

        rows = db.query(model).limit(args.limit).all()
        out = []
        for row in rows:
            item = {c.name: getattr(row, c.name) for c in row.__table__.columns}
            out.append(item)
        _print_json(out)
    finally:
        db.close()


def cmd_interactive(_args):
    """交互式录入循环。"""
    print("进入 PersonOS 交互模式。输入 help 查看命令，quit 退出。")
    while True:
        try:
            line = input("\nPersonOS> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            break

        if not line:
            continue
        if line in ("quit", "exit", "q"):
            print("再见。")
            break

        if line == "help":
            print(
                "命令示例：\n"
                "  signal <内容> [--source <来源>]\n"
                "  thought <内容> [--type observation] [--energy 5]\n"
                "  insight <statement> --thoughts <id1,id2>\n"
                "  collisions\n"
                "  review\n"
                "  ideas\n"
                "  list thoughts\n"
            )
            continue

        parts = line.split()
        cmd = parts[0]

        if cmd == "signal":
            parser = argparse.ArgumentParser()
            parser.add_argument("content", nargs="+")
            parser.add_argument("--source", default=None)
            parser.add_argument("--url", default=None)
            pargs = parser.parse_args(parts[1:])
            content = " ".join(pargs.content)
            _print_json(capture_signal(content, pargs.url, pargs.source))

        elif cmd == "thought":
            parser = argparse.ArgumentParser()
            parser.add_argument("content", nargs="+")
            parser.add_argument("--type", default="observation")
            parser.add_argument("--energy", type=int, default=5)
            parser.add_argument("--trigger", default=None)
            pargs = parser.parse_args(parts[1:])
            content = " ".join(pargs.content)
            _print_json(capture_thought(content, pargs.trigger, pargs.type, pargs.energy))

        elif cmd == "insight":
            parser = argparse.ArgumentParser()
            parser.add_argument("statement", nargs="+")
            parser.add_argument("--signals", default="")
            parser.add_argument("--thoughts", default="")
            parser.add_argument("--concepts", default="")
            pargs = parser.parse_args(parts[1:])
            statement = " ".join(pargs.statement)
            sids = [x for x in pargs.signals.split(",") if x]
            tids = [x for x in pargs.thoughts.split(",") if x]
            cnames = [x for x in pargs.concepts.split(",") if x]
            _print_json(crystallize_insight(statement, sids, tids, concept_names=cnames))

        elif cmd == "collisions":
            _print_json(find_collisions())

        elif cmd == "review":
            _print_json(weekly_review())

        elif cmd == "ideas":
            _print_json(recommend_content_ideas())

        elif cmd == "list":
            if len(parts) < 2:
                print("用法：list <entity>")
                continue
            db = get_db()
            try:
                model_map = {
                    "thoughts": Thought,
                    "signals": Signal,
                    "insights": Insight,
                }
                model = model_map.get(parts[1], Thought)
                rows = db.query(model).limit(20).all()
                for row in rows:
                    print(f"{row.id[:8]} | {getattr(row, 'content', getattr(row, 'statement', row.name))[:60]}")
            finally:
                db.close()
        else:
            print(f"未知命令：{cmd}")


# ─── 主入口 ───────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(description="PersonOS 命令行")
    sub = parser.add_subparsers(dest="command", required=True)

    # init-db
    sub.add_parser("init-db", help="初始化数据库")

    # capture signal
    p_signal = sub.add_parser("capture-signal", help="捕捉外部信号")
    p_signal.add_argument("content", help="信号内容")
    p_signal.add_argument("--source", default=None)
    p_signal.add_argument("--url", default=None)
    p_signal.add_argument("--tags", nargs="*", default=[])
    p_signal.set_defaults(func=cmd_capture_signal)

    # capture thought
    p_thought = sub.add_parser("capture-thought", help="捕捉个人想法")
    p_thought.add_argument("content", help="想法内容")
    p_thought.add_argument("--trigger", default=None)
    p_thought.add_argument("--type", default="observation")
    p_thought.add_argument("--energy", type=int, default=5)
    p_thought.set_defaults(func=cmd_capture_thought)

    # crystallize
    p_insight = sub.add_parser("crystallize", help="把证据结晶为 Insight")
    p_insight.add_argument("statement", help="核心洞察语句")
    p_insight.add_argument("--signal-ids", nargs="*", default=[])
    p_insight.add_argument("--thought-ids", nargs="*", default=[])
    p_insight.add_argument("--concept-names", nargs="*", default=[])
    p_insight.add_argument("--confidence", type=float, default=0.6)
    p_insight.set_defaults(func=cmd_crystallize)

    # collisions
    p_col = sub.add_parser("collisions", help="发现思维与信号的碰撞")
    p_col.add_argument("--min-energy", type=int, default=5)
    p_col.set_defaults(func=cmd_collisions)

    # review
    sub.add_parser("review", help="运行每周复盘").set_defaults(func=cmd_review)

    # ideas
    p_ideas = sub.add_parser("ideas", help="推荐内容选题")
    p_ideas.add_argument("--audience-id", default=None)
    p_ideas.set_defaults(func=cmd_ideas)

    # recommend action
    p_rec = sub.add_parser("recommend", help="基于 Insight 推荐最合适的输出行动")
    p_rec.add_argument("insight_id", help="Insight ID")
    p_rec.set_defaults(func=cmd_recommend)

    # create content
    p_content = sub.add_parser("create-content", help="基于 Insight 创建内容草稿")
    p_content.add_argument("--title", required=True)
    p_content.add_argument("--format", required=True)
    p_content.add_argument("--platform", required=True)
    p_content.add_argument("--insight-ids", nargs="+", required=True)
    p_content.add_argument("--audience-ids", nargs="*", default=[])
    p_content.add_argument("--body", default=None)
    p_content.set_defaults(func=cmd_create_content)

    # create product
    p_product = sub.add_parser("create-product", help="创建产品构想")
    p_product.add_argument("--name", required=True)
    p_product.add_argument("--type", required=True)
    p_product.add_argument("--description", required=True)
    p_product.add_argument("--insight-ids", nargs="*", default=[])
    p_product.add_argument("--audience-ids", nargs="*", default=[])
    p_product.add_argument("--revenue-model", default=None)
    p_product.set_defaults(func=cmd_create_product)

    # add source
    p_source = sub.add_parser("add-source", help="添加信息源")
    p_source.add_argument("--name", required=True)
    p_source.add_argument("--url", default=None)
    p_source.add_argument("--type", default="manual")
    p_source.add_argument("--trust-level", default="medium", choices=["high", "medium", "low"])
    p_source.add_argument("--tags", nargs="*", default=[])
    p_source.set_defaults(func=cmd_add_source)

    # add concept
    p_concept = sub.add_parser("add-concept", help="添加概念")
    p_concept.add_argument("--name", required=True)
    p_concept.add_argument("--definition", default=None)
    p_concept.add_argument("--my-understanding", default=None)
    p_concept.add_argument("--maturity", default="fuzzy", choices=["fuzzy", "clear", "teachable"])
    p_concept.set_defaults(func=cmd_add_concept)

    # add audience
    p_audience = sub.add_parser("add-audience", help="添加受众细分")
    p_audience.add_argument("--segment", required=True)
    p_audience.add_argument("--pain-points", nargs="*", default=[])
    p_audience.add_argument("--desired-outcomes", nargs="*", default=[])
    p_audience.add_argument("--platforms", nargs="*", default=[])
    p_audience.add_argument("--estimated-size", default=None)
    p_audience.set_defaults(func=cmd_add_audience)

    # add decision
    p_decision = sub.add_parser("add-decision", help="添加决策日志")
    p_decision.add_argument("--decision", required=True)
    p_decision.add_argument("--context", default=None)
    p_decision.add_argument("--tradeoffs", default=None)
    p_decision.add_argument("--related-goal", default=None)
    p_decision.add_argument("--energy", type=int, default=5)
    p_decision.set_defaults(func=cmd_add_decision)

    # develop thought
    p_dev = sub.add_parser("develop-thought", help="更新 Thought 的成熟度")
    p_dev.add_argument("thought_id", help="Thought ID")
    p_dev.add_argument("--maturity", default="examined", choices=["fleeting", "examined", "developed", "crystallized"])
    p_dev.set_defaults(func=cmd_develop_thought)

    # list
    p_list = sub.add_parser("list", help="列出实体")
    p_list.add_argument("entity", choices=[
        "signals", "thoughts", "insights", "concepts", "audiences",
        "contents", "products", "sources", "decisions",
    ])
    p_list.add_argument("--limit", type=int, default=20)
    p_list.set_defaults(func=cmd_list)

    # interactive
    sub.add_parser("interactive", help="进入交互模式").set_defaults(func=cmd_interactive)

    args = parser.parse_args()

    if args.command == "init-db":
        cmd_init_db(args)
    else:
        args.func(args)


if __name__ == "__main__":
    main()
