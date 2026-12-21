# 法律咨询服务平台 - 全局系统ER图

## Mermaid ER图代码

```mermaid
graph LR
    User[<b>用户<br/>User</b>]
    LawyerProfile[<b>律师详情<br/>LawyerProfile</b>]
    ConsultSession[<b>咨询会话<br/>ConsultSession</b>]
    ConsultMessage[<b>咨询消息<br/>ConsultMessage</b>]
    CaseEntrust[<b>案件委托<br/>CaseEntrust</b>]
    AiChatRecord[<b>AI对话记录<br/>AiChatRecord</b>]
    LegalCase[<b>法律判例<br/>LegalCase</b>]
    LegalKnowledge[<b>法律知识<br/>LegalKnowledge</b>]

    User ---|"<b>1:1</b> 执业信息"| LawyerProfile
    User ---|"<b>1:N</b> 发起"| ConsultSession
    User ---|"<b>1:N</b> 受托"| ConsultSession
    ConsultSession ---|"<b>1:N</b> 包含"| ConsultMessage
    User ---|"<b>1:N</b> 委托方"| CaseEntrust
    User ---|"<b>1:N</b> 受托方"| CaseEntrust
    User ---|"<b>1:N</b> 对话"| AiChatRecord

    classDef entity fill:#DBEAFE,stroke:#165DFF,stroke-width:2px,color:#000000,font-size:14px
    classDef standalone fill:#FEF3C7,stroke:#D97706,stroke-width:2px,color:#000000,font-size:14px
    class User,LawyerProfile,ConsultSession,ConsultMessage,CaseEntrust,AiChatRecord entity
    class LegalCase,LegalKnowledge standalone
```

> **图例**：蓝色矩形为关联实体，橙色矩形为独立实体（无外键关联）。连线上标注基数关系（1:1 / 1:N）及关系语义。

## 实体关系说明

| 实体 | 关系 | 目标实体 | 基数 | 说明 |
|------|------|---------|------|------|
| User | 发起 | ConsultSession | 1:N | 用户发起咨询会话 |
| User | 受托 | ConsultSession | 1:N | 律师接受咨询会话 |
| ConsultSession | 包含 | ConsultMessage | 1:N | 会话包含多条消息 |
| User | 委托方 | CaseEntrust | 1:N | 用户发起案件委托 |
| User | 受托方 | CaseEntrust | 1:N | 律师接受案件委托 |
| User | 对话 | AiChatRecord | 1:N | 用户与AI的对话记录 |
| User | 执业信息 | LawyerProfile | 1:1 | 用户与律师详情一对一 |
| LegalCase | — | — | — | 法律判例（独立实体） |
| LegalKnowledge | — | — | — | 法律知识（独立实体） |

## 关键设计说明

1. **User实体为核心**：系统所有业务实体均与User关联，通过role字段区分普通用户(user)、律师(lawyer)、管理员(admin)

2. **ConsultSession双外键设计**：同时关联user_id（咨询发起方）和lawyer_id（咨询接受方），实现用户与律师的双向咨询关系

3. **CaseEntrust双外键设计**：同时关联user_id（委托方）和lawyer_id（受托方），实现案件委托的双向关系

4. **LawyerProfile一对一关系**：仅律师角色用户拥有执业信息，通过user_id唯一关联

5. **独立实体**：LegalCase（法律判例）和LegalKnowledge（法律知识）为公共数据实体，不依赖特定用户，支持匿名访问

6. **AiChatRecord逻辑外键**：虽然代码中未定义显式ForeignKey约束，但user_id逻辑上关联User实体，实现按用户查询对话记录

## 图例说明

- 蓝色矩形：关联实体（与其他实体存在外键关系）
- 橙色矩形：独立实体（无外键关联，公共数据）
- `1:1` : 一对一关系
- `1:N` : 一对多关系

---

*生成时间：2026年7月5日*
