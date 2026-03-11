import React, { useEffect } from 'react';
import { Row, Col, Card, Statistic, Badge, Typography, Table, Tag, Progress } from 'antd';
import {
  CloudOutlined, SafetyOutlined, DeploymentUnitOutlined,
  ApartmentOutlined, CheckCircleOutlined, WarningOutlined,
} from '@ant-design/icons';
import { useAppDispatch, useAppSelector } from '@/hooks/useAppDispatch';
import { fetchBlocks, fetchUtilization } from '@/store/slices/ipamSlice';

const { Title } = Typography;

const statusColor = (s: string) => {
  const m: Record<string, string> = {
    active: 'green', failed: 'red', provisioning: 'blue',
    drifted: 'orange', decommissioned: 'default',
  };
  return m[s] ?? 'default';
};

const DashboardPage: React.FC = () => {
  const dispatch = useAppDispatch();
  const { utilization, blocks } = useAppSelector((s) => s.ipam);

  useEffect(() => {
    dispatch(fetchBlocks());
    dispatch(fetchUtilization());
  }, [dispatch]);

  // Mock summary data — replace with actual API calls
  const stats = {
    landingZones: 12,
    activeResources: 847,
    complianceScore: 91,
    openFindings: 14,
    pipelineSuccess: 98.2,
    ipUtilization: utilization?.utilization_pct ?? 34,
  };

  return (
    <div>
      <Title level={3} style={{ marginBottom: 24 }}>AutoCloud Dashboard</Title>

      {/* KPI Cards */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Landing Zones"
              value={stats.landingZones}
              prefix={<CloudOutlined style={{ color: '#1677ff' }} />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Compliance Score"
              value={stats.complianceScore}
              suffix="%"
              prefix={<SafetyOutlined style={{ color: '#52c41a' }} />}
              valueStyle={{ color: stats.complianceScore >= 90 ? '#52c41a' : '#faad14' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Open Findings"
              value={stats.openFindings}
              prefix={<WarningOutlined style={{ color: '#ff4d4f' }} />}
              valueStyle={{ color: stats.openFindings > 0 ? '#ff4d4f' : '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Active Resources"
              value={stats.activeResources}
              prefix={<ApartmentOutlined style={{ color: '#722ed1' }} />}
            />
          </Card>
        </Col>
      </Row>

      {/* IP Utilization & Pipeline Success */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} md={12}>
          <Card title="IP Address Utilization">
            <Progress
              percent={stats.ipUtilization}
              strokeColor={stats.ipUtilization > 80 ? '#ff4d4f' : '#1677ff'}
              format={(p) => `${p}% used`}
            />
            <div style={{ marginTop: 16 }}>
              {blocks.slice(0, 4).map((b) => (
                <div key={b.id} style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                  <span><Tag color="blue">{b.provider.toUpperCase()}</Tag>{b.name}</span>
                  <Tag color={b.status === 'active' ? 'green' : 'default'}>{b.cidr}</Tag>
                </div>
              ))}
            </div>
          </Card>
        </Col>
        <Col xs={24} md={12}>
          <Card title="Pipeline Success Rate (30d)">
            <Progress
              type="circle"
              percent={stats.pipelineSuccess}
              strokeColor="#52c41a"
              format={(p) => `${p}%`}
              style={{ display: 'block', textAlign: 'center' }}
            />
            <div style={{ textAlign: 'center', marginTop: 12, color: '#8c8c8c' }}>
              Based on last 30 days pipeline executions
            </div>
          </Card>
        </Col>
      </Row>

      {/* Recent Activity */}
      <Card title="Recent Provisioning Requests">
        <Table
          size="small"
          pagination={{ pageSize: 5 }}
          dataSource={[
            { key: '1', resource: 'aws_vpc', name: 'prod-vpc-us-east', env: 'production', status: 'applied', ts: '2h ago' },
            { key: '2', resource: 'aws_s3_bucket', name: 'acme-prod-audit', env: 'production', status: 'pending_approval', ts: '4h ago' },
            { key: '3', resource: 'aws_ec2_instance', name: 'api-worker-01', env: 'staging', status: 'applied', ts: '1d ago' },
            { key: '4', resource: 'azurerm_virtual_network', name: 'eu-west-vnet', env: 'production', status: 'planning', ts: '2d ago' },
          ]}
          columns={[
            { title: 'Resource', dataIndex: 'resource', render: (v: string) => <code>{v}</code> },
            { title: 'Name', dataIndex: 'name' },
            { title: 'Environment', dataIndex: 'env', render: (v: string) => <Tag>{v}</Tag> },
            {
              title: 'Status',
              dataIndex: 'status',
              render: (v: string) => (
                <Badge
                  status={v === 'applied' ? 'success' : v === 'pending_approval' ? 'warning' : 'processing'}
                  text={v.replace(/_/g, ' ')}
                />
              ),
            },
            { title: 'Time', dataIndex: 'ts' },
          ]}
        />
      </Card>
    </div>
  );
};

export default DashboardPage;
