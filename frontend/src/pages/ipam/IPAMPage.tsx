import React, { useEffect, useState } from 'react';
import {
  Typography, Card, Table, Tag, Button, Modal, Form, Input, Select,
  Row, Col, Progress, Alert, Space, Tooltip, Tabs,
} from 'antd';
import {
  PlusOutlined, WarningOutlined, CheckCircleOutlined,
  ApartmentOutlined, ExclamationCircleOutlined,
} from '@ant-design/icons';
import { useAppDispatch, useAppSelector } from '@/hooks/useAppDispatch';
import { fetchBlocks, fetchUtilization, createBlock } from '@/store/slices/ipamSlice';
import { ipamService } from '@/services/ipamService';
import { IPAMBlock } from '@/types';

const { Title, Text } = Typography;
const { Option } = Select;

const envColor: Record<string, string> = {
  production: 'red', staging: 'orange', development: 'blue', sandbox: 'cyan',
};

const IPAMPage: React.FC = () => {
  const dispatch = useAppDispatch();
  const { blocks, utilization, loading, error } = useAppSelector((s) => s.ipam);
  const [modalOpen, setModalOpen] = useState(false);
  const [conflictResult, setConflictResult] = useState<{ has_conflict: boolean; conflicts: string[] } | null>(null);
  const [checkingConflict, setCheckingConflict] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => {
    dispatch(fetchBlocks());
    dispatch(fetchUtilization());
  }, [dispatch]);

  const checkConflict = async () => {
    const cidr = form.getFieldValue('cidr');
    if (!cidr) return;
    setCheckingConflict(true);
    try {
      const result = await ipamService.checkConflict(cidr);
      setConflictResult(result);
    } catch {
      // ignore
    }
    setCheckingConflict(false);
  };

  const handleCreate = async (values: {
    cidr: string; name: string; provider: string;
    region: string; environment: string;
  }) => {
    await dispatch(createBlock(values));
    setModalOpen(false);
    form.resetFields();
    setConflictResult(null);
    dispatch(fetchUtilization());
  };

  const columns = [
    {
      title: 'CIDR',
      dataIndex: 'cidr',
      render: (v: string) => <code style={{ fontSize: 13, color: '#1677ff' }}>{v}</code>,
    },
    { title: 'Name', dataIndex: 'name' },
    {
      title: 'Provider',
      dataIndex: 'provider',
      render: (v: string) => <Tag color={v === 'aws' ? 'orange' : v === 'azure' ? 'blue' : 'green'}>{v.toUpperCase()}</Tag>,
    },
    { title: 'Region', dataIndex: 'region' },
    {
      title: 'Environment',
      dataIndex: 'environment',
      render: (v: string) => <Tag color={envColor[v] ?? 'default'}>{v}</Tag>,
    },
    {
      title: 'Utilization',
      dataIndex: 'utilization_pct',
      render: (v: number) => (
        <Progress
          percent={v ?? 0}
          size="small"
          strokeColor={(v ?? 0) > 80 ? '#ff4d4f' : '#1677ff'}
          style={{ width: 100 }}
        />
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      render: (v: string) => <Tag color={v === 'active' ? 'green' : 'default'}>{v}</Tag>,
    },
  ];

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={3} style={{ margin: 0 }}>IPAM Manager</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>
          Register Block
        </Button>
      </div>

      {error && <Alert type="error" message={error} style={{ marginBottom: 16 }} />}

      {/* Utilization Summary */}
      {utilization && (
        <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
          <Col xs={24} md={8}>
            <Card size="small">
              <div style={{ textAlign: 'center' }}>
                <Progress
                  type="dashboard"
                  percent={utilization.utilization_pct}
                  strokeColor={utilization.utilization_pct > 80 ? '#ff4d4f' : '#1677ff'}
                />
                <div style={{ marginTop: 8 }}>Overall IP Utilization</div>
              </div>
            </Card>
          </Col>
          <Col xs={24} md={16}>
            <Card size="small" title="Address Space Summary">
              <Row gutter={16}>
                <Col span={8}>
                  <Text type="secondary">Total IPs</Text>
                  <div style={{ fontSize: 24, fontWeight: 600 }}>
                    {utilization.total_ips.toLocaleString()}
                  </div>
                </Col>
                <Col span={8}>
                  <Text type="secondary">Used</Text>
                  <div style={{ fontSize: 24, fontWeight: 600, color: '#ff4d4f' }}>
                    {utilization.used_ips.toLocaleString()}
                  </div>
                </Col>
                <Col span={8}>
                  <Text type="secondary">Available</Text>
                  <div style={{ fontSize: 24, fontWeight: 600, color: '#52c41a' }}>
                    {utilization.free_ips.toLocaleString()}
                  </div>
                </Col>
              </Row>
            </Card>
          </Col>
        </Row>
      )}

      <Tabs
        items={[
          {
            key: 'blocks',
            label: 'IP Blocks',
            children: (
              <Table
                columns={columns}
                dataSource={blocks}
                rowKey="id"
                loading={loading}
                pagination={{ pageSize: 10 }}
              />
            ),
          },
          {
            key: 'conflict',
            label: 'Conflict Checker',
            children: (
              <Card>
                <Space direction="vertical" style={{ width: '100%' }}>
                  <Text>Enter a CIDR to check for conflicts with existing allocations.</Text>
                  <Space>
                    <Input
                      placeholder="10.5.0.0/16"
                      style={{ width: 200 }}
                      id="conflict-cidr-input"
                    />
                    <Button
                      type="primary"
                      loading={checkingConflict}
                      onClick={async () => {
                        const input = document.getElementById('conflict-cidr-input') as HTMLInputElement;
                        if (!input?.value) return;
                        setCheckingConflict(true);
                        try {
                          const result = await ipamService.checkConflict(input.value);
                          setConflictResult(result);
                        } finally {
                          setCheckingConflict(false);
                        }
                      }}
                    >
                      Check
                    </Button>
                  </Space>
                  {conflictResult && (
                    <Alert
                      type={conflictResult.has_conflict ? 'error' : 'success'}
                      icon={conflictResult.has_conflict ? <ExclamationCircleOutlined /> : <CheckCircleOutlined />}
                      message={conflictResult.has_conflict
                        ? `Conflict detected with: ${conflictResult.conflicts.join(', ')}`
                        : 'No conflicts found — CIDR is available'}
                    />
                  )}
                </Space>
              </Card>
            ),
          },
        ]}
      />

      {/* Create Block Modal */}
      <Modal
        title="Register IP Block"
        open={modalOpen}
        onOk={() => form.submit()}
        onCancel={() => { setModalOpen(false); setConflictResult(null); form.resetFields(); }}
        width={600}
      >
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Row gutter={16}>
            <Col span={16}>
              <Form.Item
                name="cidr"
                label="CIDR Block"
                rules={[
                  { required: true },
                  { pattern: /^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\/\d{1,2}$/, message: 'Invalid CIDR' },
                ]}
                extra="e.g. 10.0.0.0/16"
              >
                <Input placeholder="10.0.0.0/16" onBlur={checkConflict} />
              </Form.Item>
            </Col>
            <Col span={8}>
              {conflictResult && (
                <div style={{ marginTop: 30 }}>
                  <Tooltip title={conflictResult.conflicts.join(', ')}>
                    <Tag
                      color={conflictResult.has_conflict ? 'red' : 'green'}
                      icon={conflictResult.has_conflict ? <WarningOutlined /> : <CheckCircleOutlined />}
                    >
                      {conflictResult.has_conflict ? 'CONFLICT' : 'AVAILABLE'}
                    </Tag>
                  </Tooltip>
                </div>
              )}
            </Col>
          </Row>

          <Form.Item name="name" label="Name" rules={[{ required: true }]}>
            <Input placeholder="prod-vpc-us-east" />
          </Form.Item>

          <Row gutter={16}>
            <Col span={8}>
              <Form.Item name="provider" label="Provider" rules={[{ required: true }]}>
                <Select placeholder="Select">
                  <Option value="aws">AWS</Option>
                  <Option value="azure">Azure</Option>
                  <Option value="gcp">GCP</Option>
                </Select>
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item name="environment" label="Environment" rules={[{ required: true }]}>
                <Select placeholder="Select">
                  <Option value="production">Production</Option>
                  <Option value="staging">Staging</Option>
                  <Option value="development">Development</Option>
                  <Option value="sandbox">Sandbox</Option>
                </Select>
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item name="region" label="Region" rules={[{ required: true }]}>
                <Input placeholder="us-east-1" />
              </Form.Item>
            </Col>
          </Row>
        </Form>
      </Modal>
    </div>
  );
};

export default IPAMPage;
