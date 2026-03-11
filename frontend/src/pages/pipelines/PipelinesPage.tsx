import React, { useState } from 'react';
import { Card, Table, Tag, Badge, Typography, Button, Space, Progress, Row, Col, Statistic, Tooltip } from 'antd';
import {
  CheckCircleOutlined, CloseCircleOutlined, LoadingOutlined,
  PauseCircleOutlined, PlayCircleOutlined,
} from '@ant-design/icons';

const { Title } = Typography;

const MOCK_PIPELINES = [
  { id: 'pip-001', name: 'prod-vpc-us-east-1', status: 'success', stage: 'apply', triggered_by: 'jsmith@acme.com', started_at: '2024-01-15 14:30', duration: '4m 12s', stages: { secrets: 'pass', sast: 'pass', policy: 'pass', plan: 'pass', apply: 'pass' }, scm_branch: 'main', change_record: 'CHG-204891' },
  { id: 'pip-002', name: 'eu-west-vnet', status: 'awaiting_approval', stage: 'plan', triggered_by: 'mlee@acme.com', started_at: '2024-01-15 13:00', duration: '2m 05s', stages: { secrets: 'pass', sast: 'pass', policy: 'pass', plan: 'pass', apply: 'pending' }, scm_branch: 'feature/eu-expansion', change_record: null },
  { id: 'pip-003', name: 'staging-eks-cluster', status: 'running', stage: 'apply', triggered_by: 'ci-bot', started_at: '2024-01-15 15:10', duration: '7m 33s', stages: { secrets: 'pass', sast: 'pass', policy: 'pass', plan: 'pass', apply: 'running' }, scm_branch: 'main', change_record: 'CHG-204892' },
  { id: 'pip-004', name: 'dev-s3-data-lake', status: 'failed', stage: 'policy', triggered_by: 'agarcia@acme.com', started_at: '2024-01-14 09:15', duration: '1m 22s', stages: { secrets: 'pass', sast: 'pass', policy: 'fail', plan: 'skip', apply: 'skip' }, scm_branch: 'feature/data-lake', change_record: null },
];

const statusColor: Record<string, string> = {
  success: 'green', failed: 'red', running: 'blue',
  awaiting_approval: 'orange', pending: 'default', cancelled: 'default',
};

const stageIcon = (s: string) => {
  if (s === 'pass') return <CheckCircleOutlined style={{ color: '#52c41a' }} />;
  if (s === 'fail') return <CloseCircleOutlined style={{ color: '#ff4d4f' }} />;
  if (s === 'running') return <LoadingOutlined style={{ color: '#1677ff' }} />;
  if (s === 'pending') return <PauseCircleOutlined style={{ color: '#8c8c8c' }} />;
  return <span style={{ color: '#8c8c8c' }}>—</span>;
};

const PipelinesPage: React.FC = () => {
  const [pipelines] = useState(MOCK_PIPELINES);

  const stats = {
    total: pipelines.length,
    success: pipelines.filter(p => p.status === 'success').length,
    running: pipelines.filter(p => p.status === 'running').length,
    failed: pipelines.filter(p => p.status === 'failed').length,
  };

  const columns = [
    { title: 'Pipeline', dataIndex: 'name', key: 'name', render: (v: string, r: typeof MOCK_PIPELINES[0]) => (
      <span><strong>{v}</strong><br /><small style={{ color: '#8c8c8c' }}>#{r.id}</small></span>
    )},
    { title: 'Status', dataIndex: 'status', key: 'status', render: (v: string) =>
      <Badge status={v === 'success' ? 'success' : v === 'failed' ? 'error' : v === 'running' ? 'processing' : 'warning'}
        text={<Tag color={statusColor[v]}>{v.replace(/_/g, ' ')}</Tag>} />
    },
    { title: 'Pipeline Stages', key: 'stages', render: (_: unknown, r: typeof MOCK_PIPELINES[0]) => (
      <Space>
        {Object.entries(r.stages).map(([stage, result]) => (
          <Tooltip key={stage} title={`${stage}: ${result}`}>{stageIcon(result)}</Tooltip>
        ))}
      </Space>
    )},
    { title: 'Branch', dataIndex: 'scm_branch', key: 'scm_branch', render: (v: string) => <Tag>{v}</Tag> },
    { title: 'Triggered By', dataIndex: 'triggered_by', key: 'triggered_by' },
    { title: 'Started', dataIndex: 'started_at', key: 'started_at' },
    { title: 'Duration', dataIndex: 'duration', key: 'duration' },
    { title: 'Change Record', dataIndex: 'change_record', key: 'change_record',
      render: (v: string | null) => v ? <Tag color="purple">{v}</Tag> : <span style={{ color: '#ccc' }}>—</span> },
    { title: 'Actions', key: 'actions', render: (_: unknown, r: typeof MOCK_PIPELINES[0]) => (
      r.status === 'awaiting_approval'
        ? <Button type="primary" size="small">Approve</Button>
        : r.status === 'failed'
        ? <Button size="small">Retry</Button>
        : null
    )},
  ];

  return (
    <div>
      <Title level={3} style={{ marginBottom: 24 }}>CI/CD Pipelines</Title>

      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={12} sm={6}><Card><Statistic title="Total" value={stats.total} /></Card></Col>
        <Col xs={12} sm={6}><Card><Statistic title="Succeeded" value={stats.success} valueStyle={{ color: '#52c41a' }} /></Card></Col>
        <Col xs={12} sm={6}><Card><Statistic title="Running" value={stats.running} valueStyle={{ color: '#1677ff' }} /></Card></Col>
        <Col xs={12} sm={6}><Card><Statistic title="Failed" value={stats.failed} valueStyle={{ color: '#ff4d4f' }} /></Card></Col>
      </Row>

      <Card title="Recent Pipeline Executions" extra={<Button type="primary">Trigger Pipeline</Button>}>
        <Table
          dataSource={pipelines}
          columns={columns}
          rowKey="id"
          pagination={{ pageSize: 10 }}
          scroll={{ x: 1200 }}
        />
      </Card>
    </div>
  );
};

export default PipelinesPage;
