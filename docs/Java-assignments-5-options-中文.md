# 作业菜单：Java（五选一）

## 工作方式

从下面五个选项中任选一个。每个都是完整任务，对有经验的开发者大约需要 5 到 8 小时。无论选哪一个，交付物的包结构与格式都相同。要求：Java 17 或更高版本，仅使用标准库，测试使用 JUnit 4.13.2。不使用 Maven、Gradle，也不使用其他第三方库。

**时间：** 5 到 8 小时

你的解答与测试会用于评估候选人，因此**准确性比速度更重要**。评审员会在不与你沟通的情况下直接运行你的包。

## 每次提交必须包含

1. **solution/**：完整实现代码，按普通包目录存放（例如 `solution/com/example/scheduler/Scheduler.java`）。包名在各任务中给定。公共类型与方法需有简短 Javadoc；`javac -Xlint:all` 无警告；无第三方包；禁止 `System.exit`；禁止控制台输出。
2. **starter/**：与 solution 相同的包目录、相同的公共类、构造器与方法签名。方法体抛出 `UnsupportedOperationException("not implemented")`（若方法不能抛异常则返回中性值），使得每个测试单独运行都会失败，且不会挂起。
3. **tests/**：同包下的 JUnit 4 测试类，至少 30 个 `@Test` 方法，外加下文给出的 `RunTests.java`（不得修改）。每个期望值必须手工推算，**禁止**从自己的解答输出中抄录。需覆盖边界、任务说明中的每一种错误、校验顺序，以及输入未被修改。
4. **EXPLANATION.md**：写给将阅读你解答的评审员。说明核心思路、操作顺序，以及最容易出错的三个地方；对每一处指出能抓住该错误的测试名。
5. **八个注入缺陷**：编写你的解答的八个真实突变体（边界 off-by-one、规则顺序错误、遗漏分支、错误的并列打破规则等）。用测试分别跑每个突变体；每个突变体至少被一个测试抓住。在 `EXPLANATION.md` 中列出这八个缺陷。
6. **metadata.json** 与 **RUN.md**：见下方示例。
7. **可选，约 15 分钟**：把任务说明交给你选择的 AI 助手，用其代码跑你的测试，并在 `EXPLANATION.md` 中写明哪些测试失败。注明工具与模型名称。

## 质量标准

提交前请逐条核对：

- 解答在 `-Xlint:all` 下无警告编译通过，且连续三次运行全部测试通过。
- 每个测试对 `starter/` 都会失败，且 starter 本身可编译。
- 八个突变体，八个都被抓住。
- 每个期望值均为手工计算；任务说明中没有被测试忽略的规则。
- 测试不得依赖时钟、时区、locale、默认字符集、线程时序、`HashMap` 的遍历顺序，或测试中未固定的随机种子。超过 2 秒的测试过慢。
- 任务说明无需向你追问即可理解。若你曾对某条规则靠猜测，请告诉我们以便修正文本。
- 不得把 AI 写的解答或测试当作自己的工作提交。若使用了任何 AI 工具，须在 `metadata.json` 中说明。

评审员会逐行对照任务说明与你的测试，重跑突变体，并记录每一处分歧。当评审员无未解决问题时，你的工作被接受。

## 交付格式

发送一个 zip，命名为 `<initials>-<task-name>-<yyyymmdd>.zip`，例如 `ab-critical-path-20261204.zip`。不要包含 `.class`、jar、`out/`、`target/`、`.idea/` 或其他编辑器文件。

```
ab-critical-path-20261204.zip
├── PROMPT.md          你所选选项的任务说明原文（原样复制）
├── starter/           带 "not implemented" 方法体的包目录
├── solution/          完整实现的包目录
├── tests/             JUnit 4 测试类（同包）与 RunTests.java
├── EXPLANATION.md
├── metadata.json
└── RUN.md
```

### tests/RunTests.java

（每次提交相同，位于默认包；每个失败测试打印一行，若有失败则以退出码 1 退出）：

```java
import org.junit.runner.JUnitCore;
import org.junit.runner.Result;
import org.junit.runner.notification.Failure;

public class RunTests {
    public static void main(String[] args) throws Exception {
        int total = 0, failed = 0;
        for (String name : args) {
            Result r = new JUnitCore().run(Class.forName(name));
            total += r.getRunCount();
            failed += r.getFailureCount();
            for (Failure f : r.getFailures()) {
                String msg = String.valueOf(f.getMessage()).split("\n")[0];
                System.out.println("FAIL " + f.getDescription().getMethodName() + ": " + msg);
            }
        }
        System.out.println("TOTAL " + total);
        System.out.println("FAILED " + failed);
        System.exit(failed == 0 ? 0 : 1);
    }
}
```

### metadata.json

```json
{
  "task_id": "critical-path",
  "topic": "Critical-path scheduling with lags and calendars",
  "difficulty": "medium-hard",
  "tags": ["java", "graph", "scheduling"],
  "java_version": "state the exact version you used, 17 or newer",
  "rules_count": 12,
  "tests_count": 34,
  "author": "ab",
  "time_spent_hours": { "design": 1, "solution": 2, "tests": 2.5, "self_check": 1 },
  "ai_tools_used": "none",
  "self_check": {
    "tests_pass_3_runs": true,
    "no_warnings": true,
    "starter_fails": true,
    "bugs_injected": 8,
    "bugs_caught": 8
  }
}
```

### RUN.md

（将测试类名替换为你的；把 Maven Central 上的 `junit-4.13.2.jar` 与 `hamcrest-core-1.3.jar` 放到本机任意路径）：

```markdown
# How to run

From this folder (Java 17 or newer). Set JARS to the two jar files:

JARS=/path/junit-4.13.2.jar:/path/hamcrest-core-1.3.jar

# reference solution: all tests must pass
rm -rf out && mkdir out
javac -Xlint:all -cp $JARS -d out $(find solution tests -name '*.java')
java -cp out:$JARS RunTests com.example.scheduler.SchedulerTest

# starter: it must compile, and all tests must fail
rm -rf out && mkdir out
javac -cp $JARS -d out $(find starter tests -name '*.java')
java -cp out:$JARS RunTests com.example.scheduler.SchedulerTest

On Windows, use ; instead of : in the class path, and list the .java files with dir /s /b.
```

---

## 选项 1：带滞后与工作日历的关键路径调度器

每个项目规划工具的核心：根据任务、工期与依赖，计算每个任务何时开始、可延误多少，以及哪些任务决定结束日期。难点在于工作日历（周末与节假日）以及任务之间的滞后。预计时间：5 到 7 小时。

### 任务说明（此文本将成为 PROMPT.md）

实现包 `com.example.scheduler` 及下列公共类型。Java 17，仅标准库。签名固定；私有部分自行决定。

```java
package com.example.scheduler;

public record Dep(String pred, int lag) {}
public record TaskSpec(String id, int duration, java.util.List<Dep> deps) {}
public record Slot(String id, int start, int end, int lateStart, int slack, boolean critical) {}
public record Schedule(java.util.List<Slot> slots, int projectEnd, java.util.List<String> critical) {}

public class CycleException extends RuntimeException {
    public CycleException(java.util.List<String> tasks);
    public java.util.List<String> tasks();   // as given to the constructor
}

public final class Scheduler {
    public Scheduler(java.util.Set<Integer> holidays);
    public Schedule plan(java.util.List<TaskSpec> tasks);
}
```

时间为整天天数，从第 0 天起算。第 0 天是星期一。对 `d >= 0`，若 `d % 7` 为 5 或 6（周六、周日），或 `d` 在 `holidays` 中，则不是工作日（`holidays` 中小于 0 的数忽略）。任务工期以**工作日**计。`Dep(pred, lag)` 表示：该任务不能在前驱任务 `pred` 结束后再加上 `lag` 个**日历天**之前开始。

1. **放置任务。** 令 `es` 为依赖允许的最早日：对该任务所有 deps 取 `end(pred) + lag` 的最大值；若无依赖则为 0（且永不小于 0）。任务开始于 `start`：第一个 `>= es` 的工作日。`duration == 0` 的任务（里程碑）满足 `end == start`。否则任务占用 `duration` 个工作日，从 `start` 起算并跳过非工作日，`end` 为其中最后一个工作日的下一天（因此 `end` 可以是周六、周日或节假日）。任务占用区间 `[start, end)`。
2. **项目结束。** `projectEnd` 为所有任务 `end` 的最大值；空列表时为 0。
3. **最晚开始。** 对每个任务：若无任务依赖它，则 `lateEnd` 为 `projectEnd`；否则取所有含 `Dep(thisTask, lag)` 的后继任务 `s` 的 `lateStart(s) - lag` 的最小值。对 `duration > 0`，`lateStart` 是最晚的工作日，使得按规则 1 工作后任务在 `lateEnd` 或之前结束；换言之，从严格早于 `lateEnd` 的日子向前倒数 `duration` 个工作日，`lateStart` 为倒数到的最后一天。对里程碑，`lateStart` 为 `<= lateEnd` 的最晚工作日。
4. **浮动。** `slack = lateStart - start`（日历天）。若 `slack` 为 0，则任务为关键任务。
5. **结果。** `Schedule.slots()` 每个任务一个 `Slot`，按 `start` 排序，再按 `id`（`String.compareTo`）。`Schedule.critical()` 列出每个关键 slot 的 id，顺序与 `slots()` 中相同。
6. **校验。** 在任何调度之前，若出现以下情况抛出 `IllegalArgumentException`：id 为空或重复；工期为负；dep 引用不在列表中的 id；lag 为负。这些均在规则 7 之前检查，因此同时有环与上述错误时抛 `IllegalArgumentException`。不测试 null 列表、null 元素、null id 或 null dep 列表。
7. **环。** 若依赖含环（任务依赖自身也算），抛出 `CycleException`。其 `tasks()` 为所有无法放置的任务 id：反复放置“所有 deps 均已放置”的任务；最终剩余的 id 按 `String.compareTo` 排序即为答案。注意：仅依赖环上任务的任务也会包含在内。
8. **其他规则。** 一个任务可多次列出同一 pred（取较大的 `end + lag`）。任务的 deps 顺序与输入列表顺序不影响结果。`plan` 不修改参数，且可在同一 `Scheduler` 上多次调用。构造时复制 `holidays`，之后修改该集合无效。
9. **性能。** 20,000 个任务成一条链，以及 20,000 个任务带对更早任务的随机依赖（每个任务最多 5 个），应在数秒内完成。不要对依赖图使用递归（链深度会超过默认栈）。

### 示例 1

无节假日。任务：A（3 天，无依赖）、B（2 天，依赖 A lag 0）、C（4 天，依赖 A lag 0）、D（1 天，依赖 B lag 0 与 C lag 1）。

A 工作于 0、1、2。B 工作于 3、4，结束于 5（周六）。C 工作于 3、4，跳过 5、6，再工作于 7、8，结束于 9。D 需要 `max(5+0, 9+1)=10`（周四）。`projectEnd` 为 11。向后推：D 的 `lateEnd` 为 11，`lateStart` 为 10。B 的 `lateEnd = 10-0 = 10`：10 之前两个工作日是 9 与 8，故 `lateStart` 为 8。C 的 `lateEnd = 10-1 = 9`：9 之前四个工作日是 8、7、4、3，故 `lateStart` 为 3。A 的 `lateEnd = min(8, 3) = 3`，`lateStart` 为 0。slots 顺序为 A、B、C、D（按 start，再按 id：A 在 0，B 与 C 在 3，D 在 10）。`critical()` 为 `[A, C, D]`。

| id | es | start | end | lateStart | slack | critical |
|----|----|-------|-----|-----------|-------|----------|
| A | 0 | 0 | 3 | 0 | 0 | yes |
| B | 3 | 3 | 5 | 8 | 5 | no |
| C | 3 | 3 | 9 | 3 | 0 | yes |
| D | 10 | 10 | 11 | 10 | 0 | yes |

### 示例 2：节假日

相同任务，`holidays = {1, 2}`。

A 工作于 0、3、4（1、2 为节假日），结束于 5。B 与 C 从 7 开始（周一，因为 5、6 是周末）。C 工作于 7、8、9、10，结束于 11。D 需要 `max(9+0, 11+1)=12`（周六），故从周一 14 开始，结束于 15，即 `projectEnd`。`critical()` 为 `[D]`。

| id | start | end | lateStart | slack | critical |
|----|-------|-----|-----------|-------|----------|
| A | 0 | 5 | 3 | 3 | no |
| B | 7 | 9 | 10 | 3 | no |
| C | 7 | 11 | 8 | 1 | no |
| D | 14 | 15 | 14 | 0 | yes |

### 更多示例

- **里程碑与滞后：** 任务 A（5 天）、M（0 天，依赖 A lag 0）、B（1 天，依赖 M lag 2）、X（2 天，无依赖），无节假日。A 为 0 到 4，结束于 5，故 M 的 es 为 5，从周一 7 开始且 end 为 7。B 的 es = 7+2 = 9，区间 `[9, 10)`。X 为 `[0, 2)`，`lateStart` 8，`slack` 8。`projectEnd` 为 10，slots 顺序 A、X、M、B（starts 0、0、7、9），`critical()` 为 `[A, M, B]`。
- **跨周末的滞后：** A（1 天）、B（1 天，依赖 A lag 3）。A 为 `[0, 1)`；B 的 es 为 4（周五），为 `[4, 5)`。两者都是关键。
- **仅里程碑：** Z（0 天）与 Y（0 天，依赖 Z lag 3）。Z 在 0，Y 在 3，`projectEnd` 为 3，两者都是关键。
- **无任务：** 无 slots，`projectEnd` 0，`critical()` 为空。
- **环：** A 依赖 B，B 依赖 A，C 无依赖：`CycleException`，`tasks()` 为 `[A, B]`。若 C 也依赖 B，且 D 无依赖：`tasks()` 为 `[A, B, C]`。
- **错误：** 不存在任务 Q 的 `Dep("Q", 0)`、工期 -1、lag -1、空 id、两个相同 id，均抛 `IllegalArgumentException`。

---

## 选项 2：带短语与排除的 BM25 搜索索引

小型全文搜索引擎：文档进，排序结果出。打分公式与查询语言精确，每个分数都可用计算器核对。预计时间：5 到 7 小时。

### 任务说明（此文本将成为 PROMPT.md）

实现包 `com.example.search` 及下列公共类。Java 17，仅标准库。签名固定；私有部分自行决定。

```java
package com.example.search;

public final class Index {
    public record Hit(String docId, double score) {}

    public Index();
    public void add(String docId, String text);      // 添加文档，或替换同 id 的文档
    public boolean remove(String docId);             // 若删除了文档则为 true
    public int size();                               // 文档数量
    public java.util.List<Hit> search(String query, int limit);
}
```

1. **词元。** 用 `Locale.ROOT` 将文本转小写。词元是 `a`–`z` 与 `0`–`9` 的最长连续串。其他字符（空格、标点、下划线、所有非 ASCII）分隔词元。因此 `Café au-lait_2` 的词元为 `caf`、`au`、`lait`、`2`。文档长度为词元个数（空文本长度为 0，仍计入 `size()`）。
2. **add 与 remove。** 空 `docId` 的 `add` 抛 `IllegalArgumentException`。已存在 id 则完全替换旧文档。未知 id 的 `remove` 返回 false 且不改变任何内容。
3. **查询子句。** 查询从左到右读成子句列表。子句间空白跳过。子句可有前缀 `+` 或 `-`。前缀后是引号文本（从 `"` 到下一个 `"`，若无结束引号则到查询末尾）或一段非空白字符。子句文本按规则 1 分词。无词元的子句忽略。一个词元为 term 子句；两个及以上为短语子句（例如 `"brown fox"`，以及 `quick-brown`）。
4. **匹配。** 文档匹配 term 子句当且仅当含该词元；匹配短语子句当且仅当按顺序相邻包含这些词元。文档为候选当且仅当：匹配每一个无前缀的短语子句与每一个 `+` 前缀子句；不匹配任何 `-` 前缀子句；且至少包含一个打分词元（规则 5）。无前缀的 term 子句为可选。
5. **打分。** 打分词元为所有**无** `-` 前缀的子句中的去重词元，按在查询中首次出现的顺序（从左到右；短语内从左到右）。若无打分词元则结果为空。令 `N` 为文档数，`avgdl` 为平均文档长度（浮点除法），`df(t)` 为含词元 `t` 的文档数，`tf(t, d)` 为 `t` 在 `d` 中出现次数，`len(d)` 为其长度。对候选 `d`：

   ```
   idf(t) = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))
   score(d) = 对打分词元 t（按上述顺序）求和：
              idf(t) * tf(t, d) * 2.2 / (tf(t, d) + 1.2 * (0.25 + 0.75 * len(d) / avgdl))
   ```

   `tf(t, d) = 0` 的词元不加分。使用 `Math.log`，常量 2.2、1.2、0.25、0.75 原样使用。统计量始终为搜索时索引中的文档。
6. **结果。** `search` 按分数从高到低、再按 `docId`（`String.compareTo`）返回候选，最多 `limit` 个。分数按原值比较（无容差）。因按规则 5 的顺序求和，两篇文档若词元与次数相同则分数逐位相等。`limit == 0` 返回空列表；`limit < 0` 抛 `IllegalArgumentException`（即使空索引也先检查此项）。空查询、仅含 `-` 子句的查询、或空索引返回空列表。
7. **其他规则。** 返回的是调用方可修改的新列表。搜索永不改变索引。
8. **性能。** 添加 20,000 篇各 50 词元的文档不超过 2 秒；之后各含两词的 1,000 次搜索不超过 2 秒。保持倒排索引（词元到含该词元的文档）；不要对每个查询扫描全部文档。

### 工作示例

索引有四篇文档，按此顺序添加：

| id | text | tokens | length |
|----|------|--------|--------|
| d1 | The quick brown fox jumps over the lazy dog | the quick brown fox jumps over the lazy dog | 9 |
| d2 | quick quick brown dogs | quick quick brown dogs | 4 |
| d3 | The lazy cat sleeps | the lazy cat sleeps | 4 |
| d4 | Brown fox, brown dog; red fox! | brown fox brown dog red fox | 6 |

`N = 4`，`avgdl = 23/4 = 5.75`。手工核对一个分数：fox 出现在 d1 与 d4，故 `df = 2`，`idf = ln(1 + 2.5/2.5) = ln 2 = 0.693147`。对 d1，`tf = 1`，`len = 9`，分数为 `0.693147 * 2.2 / (1 + 1.2 * (0.25 + 0.75 * 9 / 5.75)) = 0.562973`。对 d4，`tf = 2`，`len = 6`，得 `0.941564`。

| query | 结果（docId，分数四舍五入到 6 位） | 说明 |
|-------|--------------------------------------|------|
| fox | d4 0.941564, d1 0.562973 | |
| Fox!! FOX | d4 0.941564, d1 0.562973 | 同一词元出现两次只计一次 |
| quick fox | d1 1.125947, d2 1.042296, d4 0.941564 | 可选词引入 d2 |
| dog fox | d4 1.622598, d1 1.125947 | d2 有 dogs 而非 dog |
| "brown fox" | d4 1.426067, d1 0.852665 | 短语必选；d2 无 fox |
| "fox brown" | d4 1.426067 | 仅 d4 有 fox 后接 brown |
| "brown fox | d4 1.426067, d1 0.852665 | 无结束引号：短语延伸到末尾 |
| quick-brown | d2 1.449694, d1 0.852665 | 一词中两个词元构成必选短语 |
| +"brown fox" dog | d4 2.107101, d1 1.415638 | 短语必选，dog 加分 |
| +quick -lazy | d2 1.042296 | d1 含 lazy 被排除 |
| lazy -dog | d3 0.791721 | d1 含 dog 被排除 |
| -fox, -quick, 空查询, nothing | 空列表 | 无打分词元，或无匹配 |
| brown with limit 2 | d4 0.484503, d2 0.407398 | d1（较低）被截断 |
| brown with limit 0 | 空列表 | |

`remove("d4")` 返回 true（`remove("zzz")` 为 false）后，`N = 3`，fox 仅得 d1 的 0.790582；brown 得 d2 0.534290、d1 0.378839。再 `add("d2", "fox fox fox")` 替换 d2：`size()` 仍为 3，fox 得 d2 0.814982、d1 0.366832。`add("e", "")` 后有 4 篇文档（一篇长度 0），fox 得 d2 1.150886、d1 0.458624。

**并列：** 两篇文档 `a = x y` 与 `b = x y`，查询 `x` 得 a 与 b 同分 0.182322（四舍五入），顺序如此。`a = zzz` 与 `b = zzz zzz`，查询 `zzz` 先 b 0.229204，再 a 0.211109。

**错误：** `add("", "text")` 与 `search("fox", -1)` 抛 `IllegalArgumentException`。

---

## 选项 3：内存 SQL 引擎（SELECT 含 WHERE、ORDER BY、LIMIT）

基于行列表的小型 SQL 引擎。看似简单，直到出现 NULL：三值逻辑是最易出错之处。预计时间：6 到 8 小时。

### 任务说明（此文本将成为 PROMPT.md）

实现包 `com.example.sql`。Java 17，仅标准库。签名固定；私有部分自行决定。

```java
package com.example.sql;

public enum Type { INT, TEXT }
public record Column(String name, Type type) {}
public record Result(java.util.List<String> columns, java.util.List<java.util.List<Object>> rows) {}

public class SqlException extends RuntimeException {
    public SqlException(String message);
}

public final class Database {
    public Database();
    public void createTable(String name, java.util.List<Column> columns);
    public void insert(String table, java.util.List<Object> row);   // 值：null、Long (INT)、String (TEXT)
    public Result query(String sql);
}
```

查询语言语法如下。关键字大小写不敏感。表名与列名匹配时忽略大小写。关键字不能用作名称。

```
query   := SELECT ( '*' | name ( ',' name )* ) FROM name
           [ WHERE expr ]
           [ ORDER BY name [ ASC | DESC ] ( ',' name [ ASC | DESC ] )* ]
           [ LIMIT integer ] [ ';' ]
expr    := and ( OR and )*
and     := not ( AND not )*
not     := NOT not | primary
primary := '(' expr ')'
         | operand ( '=' | '!=' | '<>' | '<' | '<=' | '>' | '>=' ) operand
         | name IS [ NOT ] NULL
         | operand [ NOT ] LIKE string
operand := name | integer | string
```

关键字：`SELECT FROM WHERE ORDER BY LIMIT ASC DESC AND OR NOT IS NULL LIKE`。名称是字母或下划线，后接字母、数字与下划线。整数是可选的 `-` 后直接跟数字（因此 `-5` 是一个词法单元，没有减法）；必须能放入 long。字符串用单引号，`''` 表示一个引号。空白（空格、制表符、回车、换行）分隔词法单元，其余忽略。无注释。

1. **createTable。** 表名与列名须符合上述名称且非关键字；至少一列；忽略大小写后无两列同名。表名尚不存在（忽略大小写）。否则抛 `IllegalArgumentException`。列表被复制。
2. **insert。** 未知表、列数不对、或值不是 null / INT 列的 Long / TEXT 列的 String（`Integer` 不对）抛 `IllegalArgumentException`，且不插入。行被复制。按插入顺序保存。
3. **query 中的错误。** 查询中的每个问题都抛 `SqlException`：语法错误（含未结束字符串、非语法字符、过大整数、负 LIMIT、可选 `;` 之后的任何内容）、未知表、未知列（含 ORDER BY）、INT 与 TEXT 操作数比较、非 TEXT 上的 LIKE、字面上的 IS NULL、模式不是字符串。`NULL` 作为操作数（如 `age = NULL`）是语法错误。整条查询在读取任何行之前检查完毕，故错误从不依赖数据。
4. **值。** 整数按数值比较，字符串用 `String.compareTo`。结果值为 Long、String 或 null。
5. **三值逻辑。** 与 NULL（来自列）的比较为 unknown。`NOT unknown` 为 unknown。AND：一侧为 false 则为 false，否则一侧为 unknown 则为 unknown，否则为 true。OR：一侧为 true 则为 true，否则一侧为 unknown 则为 unknown，否则为 false。`IS NULL` 与 `IS NOT NULL` 永不为 unknown。`x LIKE p` 在 `x` 为 NULL 时为 unknown。WHERE 仅当条件为 true 时保留行。无 WHERE 则保留全部行。
6. **LIKE。** `%` 匹配任意个字符（含零个），`_` 匹配恰好一个字符，其他字符匹配自身，且须整值匹配。区分大小写。无转义字符。`NOT LIKE` 为其否定（LIKE 为 unknown 时亦为 unknown）。
7. **ORDER BY。** 先按第一列名，再第二列，以此类推；默认 ASC。NULL 小于任何其他值，故 ASC 时在前、DESC 时在后。所有键相等的行保持插入顺序（稳定排序）。无 ORDER BY 则按插入顺序。ORDER BY 列不必出现在 select 列表中。
8. **LIMIT n** 保留排序后前 n 行；`LIMIT 0` 无行。
9. **结果。** `columns` 为 `createTable` 中声明的列名（非查询中的大小写），对 `*` 则为声明顺序的全部列。同一列可选两次。`rows` 每行一个列表，值顺序与 `columns` 一致。修改返回列表永不改变数据库。
10. **性能。** 20,000 行的表与 100 次带三条件 WHERE、两列 ORDER BY 的查询合计不超过 2 秒。

### 工作示例

表 `people` 列：`id INT, name TEXT, age INT, city TEXT`，行如下（NULL 即 null）：

| id | name | age | city |
|----|------|-----|------|
| 1 | Alice | 30 | Brno |
| 2 | Bob | NULL | Praha |
| 3 | Carol | 25 | NULL |
| 4 | Dave | 30 | Brno |
| 5 | O'Neil | 41 | Praha |
| 6 | Eve | 25 | Ostrava |

| query | 结果（所选列的行） |
|-------|-------------------|
| select name, age from PEOPLE where age = 30 | 列 name, age：(Alice, 30), (Dave, 30) |
| SELECT name FROM people WHERE age != 30 | Carol, O'Neil, Eve（Bob 排除：NULL != 30 为 unknown） |
| SELECT name FROM people WHERE NOT age = 30 | Carol, O'Neil, Eve |
| SELECT name FROM people WHERE age > 25 ORDER BY name DESC | O'Neil, Dave, Alice |
| SELECT name FROM people WHERE age = 30 OR city = 'Praha' | Alice, Bob, Dave, O'Neil（Bob：unknown OR true 为 true） |
| SELECT name FROM people WHERE age = 30 AND city = 'Brno' OR id = 2 | Alice, Bob, Dave（AND 比 OR 绑得更紧） |
| SELECT name FROM people WHERE NOT (age = 30 OR city = 'Praha') | Eve（Carol：false OR unknown 为 unknown，其 NOT 亦然） |
| SELECT name FROM people WHERE age IS NULL | Bob |
| SELECT name FROM people WHERE city IS NOT NULL AND age IS NOT NULL ORDER BY age, name DESC | Eve, Dave, Alice, O'Neil |
| SELECT id FROM people ORDER BY age, id | 2, 3, 6, 1, 4, 5（NULL age 在前，并列按 id） |
| SELECT id, name FROM people ORDER BY age DESC, id LIMIT 3 | (5, O'Neil), (1, Alice), (4, Dave) |
| SELECT name FROM people WHERE name LIKE '%a%' | Carol, Dave（区分大小写：Alice 无小写 a） |
| SELECT name FROM people WHERE name NOT LIKE '_o%' | Alice, Carol, Dave, O'Neil, Eve（Bob 匹配 `_o%`） |
| SELECT name FROM people WHERE name = 'O''Neil' | O'Neil |
| SELECT name FROM people WHERE (age = 25 OR age = 41) AND NOT city = 'Ostrava' | O'Neil（Carol 的 city 为 unknown） |
| SELECT name FROM people WHERE id <> 1 AND id < 3 | Bob |
| SELECT name FROM people WHERE age > -5 ORDER BY id LIMIT 0 | 无行，列 name |
| SELECT name FROM people LIMIT 2; | Alice, Bob |
| SELECT * FROM people | 列 id, name, age, city 与全部六行 |

以下查询抛 `SqlException`：`SELECT nme FROM people`（未知列）、`SELECT name FROM nope`（未知表）、`SELECT name FROM people WHERE age = 'x'`（类型）、`SELECT name FROM people WHERE age LIKE '1%'`（对 INT 使用 LIKE）、`SELECT name FROM people WHERE`（缺表达式）、`SELECT name people`（缺 FROM）、`SELECT name FROM people LIMIT -1`、`SELECT name FROM people WHERE name = 'abc`（未结束字符串）、`SELECT name FROM people WHERE age = NULL`、`SELECT name FROM people ORDER BY zip`，以及 `SELECT name FROM people WHERE age = 1 garbage`。

设置方面：`createTable("t", List.of())`、`createTable("select", ...)`、再建名为 `PEOPLE` 的表、两列 `a` 与 `A`，均抛 `IllegalArgumentException`；`insert("people", List.of(1L, "x"))`（值过少）以及 id 为 Integer 7 的行同样如此。

---

## 选项 4：带降采样层级与保留期的时序存储

监控系统如何廉价保存多年指标：近期细粒度桶，较旧粗粒度桶，最旧丢弃。易错点在层级选择、窗口对齐、乱序点，以及 FIRST 与 LAST。预计时间：5 到 7 小时。

### 任务说明（此文本将成为 PROMPT.md）

实现包 `com.example.tsdb`。Java 17，仅标准库。签名固定；私有部分自行决定。

```java
package com.example.tsdb;

public record Tier(long resolution, long retention) {}
public enum Agg { MIN, MAX, SUM, COUNT, AVG, FIRST, LAST }
public record Bucket(long start, long count, double value) {}

public class NoTierException extends RuntimeException {
    public NoTierException(String message);
}

public final class Series {
    public Series(java.util.List<Tier> tiers);                    // 最细层级在前
    public void add(long ts, double value);
    public void compact(long now);
    public java.util.List<Bucket> query(long from, long to, long step, Agg agg, long now);
    public int cellCount(int tier);                               // 层级 `tier`（0 = 最细）中存储的单元数
}
```

时间为整数（可理解为毫秒）。层级将点存为单元：时间 `ts`、分辨率 `r` 的单元起点为 `(ts / r) * r`，覆盖 `[start, start + r)`。单元仅保留回答每种 Agg 所需信息：点数、和、最小与最大、最小 ts 点的值（first）、最大 ts 点的值（last）。

1. **构造器。** `tiers` 不可为空。每个 resolution 须大于 0，每个 retention 至少等于其 resolution。对第一个之后的每个层级：resolution 须为前一层的倍数且更大，retention 须大于前一层。否则抛 `IllegalArgumentException`。列表被复制。
2. **add(ts, value)。** `ts < 0`，或值为 NaN / 无穷，抛 `IllegalArgumentException`（且不存储）。否则该点写入每一层的对应单元，不论新旧。点可乱序到达。两 ts 相同时，先到达的为 first，后到达的为 last。
3. **compact(now)。** `now < 0` 抛 `IllegalArgumentException`。对每一层，删除所有满足 `start + resolution <= now - retention` 的单元。不删除其他内容。
4. **cellCount(tier)** 为该层当前存储的单元数。越界下标抛 `IndexOutOfBoundsException`。
5. **query(from, to, step, agg, now)。** 先按此顺序检查，失败则抛 `IllegalArgumentException`：`from >= 0`、`from < to`、`step > 0`、`from % step == 0`、`to % step == 0`、`now >= 0`。
6. **层级选择。** 使用第一个（最细）满足 `step % resolution == 0` 且 `from >= now - retention` 的层级。若无则抛 `NoTierException`。选择仅依赖参数，不依赖已存储内容。查询读取所选层在该时刻已存储的内容（用更大 `now` 压缩过的层可能已丢失单元）。
7. **窗口。** 查询按窗口 `[w, w + step)` 回答，其中 `w = from, from + step, ...` 且 `w < to`。因 step 是层 resolution 的倍数，层的每个单元落在一个窗口内。对每个至少含一个已存单元的窗口，结果有一个 `Bucket(w, count, value)`，按 `w` 排序。`count` 为这些单元中点数之和。无单元的窗口省略。`value`：MIN/MAX 取各单元最小/最大；SUM；COUNT（与 count 相同的 double）；AVG = sum / count；FIRST 取具有最小 first-ts 的单元的 first 值（ts 相同时取 start 更小的单元）；LAST 取具有最大 last-ts 的单元的 last 值（ts 相同时取 start 更大的单元）。求和顺序：单元内按点到达顺序，再按单元 start 从小到大。测试比较 double 时容差 `1e-9`。
8. **性能。** 三层系列上 200,000 次 add 不超过 2 秒。类似 `query(0, 1_000_000_000_000L, 1_000_000_000L, ...)` 且仅几百个单元时，不得遍历所有窗口（此处 1,000 个，但 step 为 1 时会有 10^12 个）：应从已存单元出发。含 50,000 单元的系列上 1,000 次查询不超过 2 秒。

### 工作示例

三层：`Tier(10, 100)`、`Tier(60, 600)`、`Tier(600, 6000)`。按顺序添加点 `(ts, value)`：`(5, 1.0)`, `(12, 3.0)`, `(18, 5.0)`, `(25, 2.0)`, `(61, 4.0)`, `(65, 6.0)`, `(130, 10.0)`, `(12, 7.0)`, `(18, 0.5)`。

当前存在的单元：

| tier | cells（start: count, sum, min, max, first, last） |
|------|--------------------------------------------------|
| 0（resolution 10） | 0: 1, 1.0, 1.0, 1.0, 1.0, 1.0 · 10: 4, 15.5, 0.5, 7.0, 3.0, 0.5 · 20: 1, 2.0, 2.0, 2.0, 2.0, 2.0 · 60: 2, 10.0, 4.0, 6.0, 4.0, 6.0 · 130: 1, 10.0, 10.0, 10.0, 10.0, 10.0 |
| 1（resolution 60） | 0: 6, 18.5, 0.5, 7.0, 1.0, 2.0 · 60: 2, 10.0, 4.0, 6.0, 4.0, 6.0 · 120: 1, 10.0, 10.0, 10.0, 10.0, 10.0 |
| 2（resolution 600） | 0: 9, 38.5, 0.5, 10.0, 1.0, 10.0 |

在 tier 0 的单元 10 中，点为 `(12, 3.0)`, `(18, 5.0)`, `(12, 7.0)`, `(18, 0.5)`。first 为 3.0（时间 12 两个点中先到的），last 为 0.5（时间 18 两个点中后到的）。tier 1 单元 0 的 last 为 2.0：该处最大 ts 的点是 `(25, 2.0)`。故 `cellCount(0)` 为 5，`cellCount(1)` 为 3，`cellCount(2)` 为 1。

`query(0, 40, 20, agg, 100)`：满足 `20 % resolution == 0` 且 `0 >= 100 - retention` 的最细层是 tier 0（`0 >= 0`）。窗口为 `[0, 20)`（单元 0 与 10）与 `[20, 40)`（单元 20）：

| agg | window 0 | window 20 |
|-----|----------|----------|
| MIN | Bucket(0, 5, 0.5) | Bucket(20, 1, 2.0) |
| MAX | Bucket(0, 5, 7.0) | Bucket(20, 1, 2.0) |
| SUM | Bucket(0, 5, 16.5) | Bucket(20, 1, 2.0) |
| COUNT | Bucket(0, 5, 5.0) | Bucket(20, 1, 1.0) |
| AVG | Bucket(0, 5, 3.3) | Bucket(20, 1, 2.0) |
| FIRST | Bucket(0, 5, 1.0) | Bucket(20, 1, 2.0) |
| LAST | Bucket(0, 5, 0.5) | Bucket(20, 1, 2.0) |

同一系列上的其他查询（SUM）：

- `query(0, 180, 60, SUM, 100)` 与 `query(0, 180, 60, SUM, 150)` 均得 `Bucket(0, 6, 18.5)`, `Bucket(60, 2, 10.0)`, `Bucket(120, 1, 10.0)`。`now = 100` 用 tier 0；`now = 150` 时 tier 0 过短（`0 >= 50` 为假），故用 tier 1。
- `query(0, 180, 20, SUM, 150)` 抛 `NoTierException`：仅 tier 0 的 resolution 整除 20，但过短。
- `query(0, 180, 60, SUM, 1000)` 抛 `NoTierException`：tier 0 与 1 过短，且 60 不是 600 的倍数。
- `query(0, 1200, 600, AVG, 1000)` 仅得 `Bucket(0, 9, 4.2777777778)`（即 38.5 / 9；窗口 `[600, 1200)` 无单元故省略）。
- `query(30, 60, 20, SUM, 100)`（30 不是 20 的倍数）、`query(40, 40, 20, SUM, 100)` 与 `query(0, 60, 0, SUM, 100)` 抛 `IllegalArgumentException`。

**压缩：** `compact(100)` 什么都不删（cellCount 仍为 5、3、1）。`compact(150)` 后，tier 0 失去单元 0、10、20（`start + 10 <= 50`），保留 60 与 130：`cellCount(0)` 为 2。此时 `query(0, 180, 60, SUM, 100)` 仍用 tier 0，仅得 `Bucket(60, 2, 10.0)` 与 `Bucket(120, 1, 10.0)`；同一查询 `now = 150` 用 tier 1，仍得三个桶。`compact(700)` 后 tier 0 为空，tier 1 有单元 60 与 120（单元 0：`0 + 60 <= 100`），tier 2 有单元 0。`compact(6700)` 后各层皆空。

**并列与合并：** 单层 `Tier(10, 100)`，点 `(5, 1.0)`, `(5, 2.0)`, `(3, 9.0)`, `(7, 4.0)`, `(7, 5.0)`：`query(0, 10, 10, FIRST, 50)` 得 `Bucket(0, 5, 9.0)`（最小 ts 为 3）；LAST 得 `Bucket(0, 5, 5.0)`（时间 7 两个点中后到的）。`Tier(10, 100)`, `Tier(60, 600)` 与点 `(15, 1.0)`, `(5, 2.0)`, `(25, 3.0)`, `(25, 4.0)`：step 60 的 FIRST 得 `Bucket(0, 4, 2.0)`，LAST 得 `Bucket(0, 4, 4.0)`；step 10 的 LAST 得 `Bucket(0, 1, 2.0)`, `Bucket(10, 1, 1.0)`, `Bucket(20, 2, 4.0)`。

**错误：** 层级列表 `[]`、`[Tier(0, 5)]`、`[Tier(10, 5)]`、`[Tier(10, 100), Tier(15, 200)]`（15 不是 10 的倍数）、`[Tier(10, 100), Tier(10, 200)]`、`[Tier(10, 100), Tier(60, 100)]` 均抛 `IllegalArgumentException`。`add(-1, 1.0)`、`add(0, Double.NaN)`、`compact(-1)` 亦然。

---

## 选项 5：带预写日志与崩溃恢复的幂等账本

每个支付 API 背后的模式：带幂等键的请求可安全重试；每次变更在生效前写入日志；崩溃后从日志重建状态。难点在步骤顺序、半写的最后一行，以及保持重试结果一致。预计时间：6 到 8 小时。

### 任务说明（此文本将成为 PROMPT.md）

实现包 `com.example.wal`。Java 17，仅标准库（允许 `java.util.zip.CRC32`）。签名固定；私有部分自行决定。`Journal` 接口由测试实现，不由你实现。

```java
package com.example.wal;

public interface Journal {
    void append(String line) throws java.io.IOException;           // 返回时该行已存储
    java.util.List<String> readAll() throws java.io.IOException;   // 全部行，最旧在前
    void truncateTo(int lineCount) throws java.io.IOException;     // 仅保留前 lineCount 行
}

public enum Status { APPLIED, REJECTED }
public record Outcome(Status status, long balance) {}

public class KeyConflictException extends RuntimeException {
    public KeyConflictException(String message);
}
public class JournalException extends RuntimeException {
    public JournalException(String message, Throwable cause);
}
public class CorruptJournalException extends RuntimeException {
    public CorruptJournalException(int line);
    public int line();                       // 1-based 行号
}

public final class Ledger {
    public Ledger(Journal journal);                                           // 新建空账本；不读日志
    public static Ledger recover(Journal journal) throws java.io.IOException; // 从日志重建账本

    public Outcome deposit(String key, String account, long amount);
    public Outcome withdraw(String key, String account, long amount);
    public Outcome transfer(String key, String from, String to, long amount);
    public long balance(String account);     // 从未使用过的账户为 0
    public boolean seen(String key);
}
```

金额为最小货币单位。账户自首次使用起存在，起始为 0。

1. **参数。** 若 key 或账户为空、`amount <= 0`、`from.equals(to)`，或 key/账户含字符 `|`、`\n`、`\r`，抛 `IllegalArgumentException`。此项最先检查。不测试 null 参数。
2. **幂等。** 一次调用的请求由其种类（deposit / withdraw / transfer）、账户与金额构成（不含 key）。若 key 已用过且请求相同，返回已存的 Outcome，不改状态、不写日志。若 key 已用过但请求不同，抛 `KeyConflictException` 且不改状态。一旦操作已记入日志，key 即已使用，无论操作被应用还是拒绝。
3. **结果。** deposit 状态恒为 APPLIED。若源账户（`account` 或 `from`）余额小于 amount，则 withdraw / transfer 为 REJECTED：不改余额，但仍记日志且占用 key。否则为 APPLIED。Outcome 中的 balance 为操作后 `account`（或 `from`）的余额（被拒绝时为未改余额）。某 key 的已存 Outcome 永不改变，故被拒绝的提现重试仍拒绝，并带旧余额，即使之后已有入账。
4. **溢出。** 若 deposit，或 transfer 的收款方，会使余额超过 `Long.MAX_VALUE`，抛 `IllegalArgumentException`；不改状态、不写日志，key 仍未使用。
5. **预写。** 对新 key：计算 outcome → 构建日志行（规则 6）→ 调用 `journal.append(line)` → **仅在其返回后** 改余额并标记 key 已用。若 append 抛 `IOException`，则抛 `JournalException`（以其为 cause）；余额与 keys 与调用前完全一致，故稍后可重试同一调用。
6. **日志行。** 字段用 `|` 分隔，末尾再跟 `|` 与校验和。校验和为最后那个 `|` 之前全部内容 UTF-8 字节的 CRC-32（`java.util.zip.CRC32`），写成恰好 8 位小写十六进制。入账与出账：`key|D|account|amount|S|balance|checksum` 与 `key|W|account|amount|S|balance|checksum`。转账：`key|T|from|to|amount|S|balance|checksum`。S 为 A（applied）或 R（rejected）；balance 为 Outcome 余额，十进制、无正号、无前导零。
7. **recover(journal)。** 读全部行，从第一条到最后一条重放到使用同一 journal 的新 Ledger。行有效当且仅当：字段数符合种类（D/W/T）；校验和正确；amount 为正十进制数；key 未被更早行使用；账户非空且 from ≠ to；对 A 行，应用后源余额等于 balance（deposit 加，withdraw/transfer 减，transfer 还向 to 加）且非负；对 R 行，种类为 W 或 T，源账户当前余额等于 balance 且小于 amount。有效行被应用（R 行仅用已存 Outcome 标记 key 已用）。若无效行是最后一行，视为崩溃撕写：忽略并调用 `journal.truncateTo(n - 1)`（n 为读到的行数）。若无效行不是最后一行，抛 `CorruptJournalException`，带其 1-based 行号。空日志得空账本。journal 的 `IOException` 原样抛出。
8. **线程。** 所有方法可多线程安全调用。同一 key 的并发调用必须只应用一次操作、只写一行日志。transfer 绝不能被 `balance` 看到半完成状态。
9. **性能。** 100,000 次操作（内存 journal）以及随后对该 journal 的 recover，各自不超过 2 秒。

### 工作示例

在空 journal 上新建 Ledger。每次调用后的日志行如下。

| call | returns | line written |
|------|---------|--------------|
| deposit("k1", "alice", 1000) | Outcome(APPLIED, 1000) | k1\|D\|alice\|1000\|A\|1000\|b41a5d09 |
| withdraw("k2", "alice", 300) | Outcome(APPLIED, 700) | k2\|W\|alice\|300\|A\|700\|08035b6e |
| withdraw("k3", "alice", 5000) | Outcome(REJECTED, 700) | k3\|W\|alice\|5000\|R\|700\|3a448886 |
| transfer("k4", "alice", "bob", 200) | Outcome(APPLIED, 500) | k4\|T\|alice\|bob\|200\|A\|500\|a712d12d |

字段分隔符为字符 `|`。此时 `balance("alice")` 为 500，`balance("bob")` 为 200。

- 再次 `deposit("k1", "alice", 1000)` 返回 `Outcome(APPLIED, 1000)`（已存 outcome，非当前余额），日志仍为 4 行。
- `deposit("k1", "alice", 999)`、`withdraw("k1", "alice", 1000)`、`deposit("k1", "bob", 1000)` 抛 `KeyConflictException`。
- `deposit("k6", "alice", 10000)`（`Outcome(APPLIED, 10500)`）之后，`withdraw("k3", "alice", 5000)` 仍返回 `Outcome(REJECTED, 700)`，日志有 5 行。
- 下一次 append 失败：`deposit("k7", "bob", 5)` 抛 `JournalException`，`balance("bob")` 仍为 200，`seen("k7")` 为 false。journal 恢复后，同一调用返回 `Outcome(APPLIED, 205)`。
- 对该 journal 副本做 recover，得 alice 10500、bob 205，对 k1–k4、k6、k7 的 `seen` 为 true，且 `withdraw("k3", "alice", 5000)` 返回 `Outcome(REJECTED, 700)`。

**崩溃情形**（使用上述四行 L1 到 L4）：

| journal | recover 行为 |
|---------|--------------|
| L1, L2, L3, L4, "k5\|D\|alice\|1000\|A\|15" | 最后一行被截断（校验和不匹配）：忽略并 `truncateTo(4)`；alice 500, bob 200 |
| L1, L2, L3, L4，但 L4 最后一个字符被改 | L4 无效且是最后一行：`truncateTo(3)`；alice 700，且 `seen("k4")` 为 false |
| L1, L2', L3，其中 L2' 为校验和被改的 L2 | `CorruptJournalException`，`line()` 为 2 |
| L1, L1, L3 | `CorruptJournalException`，`line()` 为 2（key k1 用了两次） |
| L1, k2\|W\|alice\|300\|A\|650\|74b6c51c, L3 | 校验和正确但余额应为 700：`CorruptJournalException`，`line()` 为 2 |
| （无行） | 空账本 |

带丢弃行的恢复之后，账本可继续：新操作追加在剩余行之后。

**错误：** `deposit("", "a", 1)`、`deposit("k", "", 1)`、`deposit("k", "a", 0)`、`withdraw("k", "a", -5)`、`transfer("k", "a", "a", 1)`、`deposit("k|1", "a", 1)`、`deposit("k", "a\nb", 1)` 抛 `IllegalArgumentException`；对已有 `Long.MAX_VALUE` 的账户再 `deposit("k", "a", 1)` 亦然（先存入 `Long.MAX_VALUE`）。
