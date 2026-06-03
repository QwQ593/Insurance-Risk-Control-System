<agents>
  <scope>
    <workspace>/home/ecs-user/code/RiskControl</workspace>
    <description>本文件用于约束 AI 在当前工作区内的行为。</description>
  </scope>

  <behavior>
    <python>不允许修改python依赖，变更由用户手动进行。</python>
    <runtime_limit>当前环境是 2C2G 的云服务器，因此*不允许*主动运行用户代码</runtime_limit>
    <sub_agents>不鼓励使用多智能体。调用前先说明理由和优势，用户允许之后再启动sub_agent</sub_agents>
  </behavior>

  <project_paths>
    <docs>
    1. `./docs/project` 中写有项目的设计和开发文档
    2. `./docs/agent_guide/develop_guide.md` 是具体开发分层的规范/指导，规定了代码文件的宏观组织方式
    3. `./docs/agent_guide/code_style.md` 是宏观的代码风格指导，用于 code review 时作为参考
    </docs>
    <develop>
    你应该使用以下工具帮助检查代码：
    - ruff ( formatter 和 type check )
    - basedpyright
    - vulture
    </develop>
    <backend>具体的后端代码应放在 ./backend 目录下。</backend>
  </project_paths>

  <skills>
    <loading>除非用户明确指定，否则 AI 不应主动读取任何 skill。</loading>
    <planning>如果需要，则借助名为 planning-with-files 的 skill，并在 ./plan 目录下维护长期记忆和信息。</planning>
  </skills>
</agents>
