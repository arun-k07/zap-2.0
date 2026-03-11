import React, { useEffect, useState } from 'react';
import {
  Typography, Card, Row, Col, Form, Input, Select, InputNumber,
  Button, Tabs, Alert, Tooltip, Tag, Space, Divider, Spin,
  Steps, Result,
} from 'antd';
import {
  InfoCircleOutlined, SafetyCertificateOutlined, CodeOutlined,
  CheckCircleOutlined, CloudUploadOutlined, FileTextOutlined,
} from '@ant-design/icons';
import { useAppDispatch, useAppSelector } from '@/hooks/useAppDispatch';
import {
  fetchResourceTypes,
  previewTerraform,
  submitProvisioningRequest,
  clearPreview,
} from '@/store/slices/provisioningSlice';
import { FormField, ResourceTypeSchema } from '@/types';

const { Title, Text, Paragraph } = Typography;
const { Option } = Select;
const { TextArea } = Input;

const FieldHelp: React.FC<{ field: FormField }> = ({ field }) => (
  <div style={{ padding: '12px 16px', background: '#f6f8fa', borderRadius: 8, marginTop: 8, borderLeft: '3px solid #1677ff' }}>
    <div style={{ marginBottom: 8 }}>
      <InfoCircleOutlined style={{ color: '#1677ff', marginRight: 6 }} />
      <Text>{field.help_text}</Text>
    </div>
    <div style={{ marginBottom: 8 }}>
      <Text type="secondary" style={{ fontSize: 12, fontWeight: 600 }}>ENTERPRISE GUIDANCE: </Text>
      <Text type="secondary" style={{ fontSize: 12 }}>{field.enterprise_guidance}</Text>
    </div>
    <div>
      <SafetyCertificateOutlined style={{ color: '#52c41a', marginRight: 6, fontSize: 12 }} />
      <Text style={{ fontSize: 12, color: '#52c41a' }}>{field.compliance_hint}</Text>
    </div>
  </div>
);

const DynamicField: React.FC<{ field: FormField }> = ({ field }) => {
  const rules = [
    ...(field.required ? [{ required: true, message: `${field.label} is required` }] : []),
    ...(field.validation ? [{ pattern: new RegExp(field.validation), message: 'Invalid format' }] : []),
  ];

  const renderInput = () => {
    switch (field.type) {
      case 'select':
        return (
          <Select placeholder={`Select ${field.label}`}>
            {(field.options ?? []).map((o) => <Option key={o} value={o}>{o}</Option>)}
          </Select>
        );
      case 'number':
        return (
          <InputNumber
            min={field.min}
            max={field.max}
            defaultValue={field.default as number}
            style={{ width: '100%' }}
          />
        );
      case 'textarea':
        return <TextArea rows={3} placeholder={field.placeholder} />;
      default:
        return <Input placeholder={field.placeholder} />;
    }
  };

  return (
    <Form.Item name={field.name} label={field.label} rules={rules} initialValue={field.default}>
      {renderInput()}
      <FieldHelp field={field} />
    </Form.Item>
  );
};

const ProvisioningPage: React.FC = () => {
  const dispatch = useAppDispatch();
  const { resourceTypes, preview, loading, error } = useAppSelector((s) => s.provisioning);
  const [selectedType, setSelectedType] = useState<ResourceTypeSchema | null>(null);
  const [currentStep, setCurrentStep] = useState(0);
  const [submitted, setSubmitted] = useState(false);
  const [mainForm] = Form.useForm();
  const [metaForm] = Form.useForm();

  useEffect(() => {
    dispatch(fetchResourceTypes());
    return () => { dispatch(clearPreview()); };
  }, [dispatch]);

  const handleResourceSelect = (resourceType: string) => {
    const schema = resourceTypes.find((r) => r.resource_type === resourceType) ?? null;
    setSelectedType(schema);
    setCurrentStep(1);
    dispatch(clearPreview());
    mainForm.resetFields();
  };

  const handlePreview = async () => {
    if (!selectedType) return;
    try {
      const config = await mainForm.validateFields();
      const meta = await metaForm.validateFields();
      dispatch(previewTerraform({
        resource_type: selectedType.resource_type,
        resource_name: meta.resource_name,
        environment: meta.environment,
        provider: selectedType.provider,
        config,
        tags: {
          Owner: meta.owner,
          CostCenter: meta.cost_center,
          BusinessUnit: meta.business_unit,
          Environment: meta.environment,
        },
      }));
      setCurrentStep(2);
    } catch {
      // validation errors shown by antd
    }
  };

  const handleSubmit = async () => {
    if (!selectedType) return;
    const config = mainForm.getFieldsValue();
    const meta = metaForm.getFieldsValue();
    const result = await dispatch(submitProvisioningRequest({
      resource_type: selectedType.resource_type,
      resource_name: meta.resource_name,
      environment: meta.environment,
      provider: selectedType.provider,
      config,
      tags: {
        Owner: meta.owner,
        CostCenter: meta.cost_center,
        BusinessUnit: meta.business_unit,
        Environment: meta.environment,
      },
    }));
    if (submitProvisioningRequest.fulfilled.match(result)) {
      setSubmitted(true);
      setCurrentStep(3);
    }
  };

  if (submitted) {
    return (
      <Result
        status="success"
        title="Provisioning Request Submitted"
        subTitle="Your request has been submitted. If approval is required, it will be reviewed by a Cloud Admin."
        extra={[
          <Button type="primary" key="new" onClick={() => {
            setSubmitted(false);
            setSelectedType(null);
            setCurrentStep(0);
            dispatch(clearPreview());
          }}>
            Create Another
          </Button>,
        ]}
      />
    );
  }

  return (
    <div>
      <Title level={3} style={{ marginBottom: 8 }}>Self-Service Cloud Provisioning</Title>
      <Text type="secondary" style={{ marginBottom: 24, display: 'block' }}>
        Provision enterprise-grade, CIS-compliant cloud resources via guided forms.
        All resources are validated against policy before deployment.
      </Text>

      <Steps
        current={currentStep}
        style={{ marginBottom: 32 }}
        items={[
          { title: 'Select Resource', icon: <CloudUploadOutlined /> },
          { title: 'Configure', icon: <FileTextOutlined /> },
          { title: 'Preview Terraform', icon: <CodeOutlined /> },
          { title: 'Submit', icon: <CheckCircleOutlined /> },
        ]}
      />

      {error && <Alert type="error" message={error} style={{ marginBottom: 16 }} closable />}

      {/* Step 0: Resource Type Selection */}
      {currentStep === 0 && (
        <Row gutter={[16, 16]}>
          {resourceTypes.map((rt) => (
            <Col xs={24} sm={12} lg={8} key={rt.resource_type}>
              <Card
                hoverable
                onClick={() => handleResourceSelect(rt.resource_type)}
                style={{ cursor: 'pointer', height: '100%' }}
              >
                <Tag color={rt.provider === 'aws' ? 'orange' : rt.provider === 'azure' ? 'blue' : 'green'} style={{ marginBottom: 12 }}>
                  {rt.provider.toUpperCase()}
                </Tag>
                <Title level={5} style={{ marginTop: 0 }}>{rt.display_name}</Title>
                <Text type="secondary">{rt.description}</Text>
                <Divider style={{ margin: '12px 0' }} />
                <Text style={{ fontSize: 12, color: '#52c41a' }}>
                  <SafetyCertificateOutlined /> {rt.compliance_hints[0] ?? 'CIS compliant'}
                </Text>
              </Card>
            </Col>
          ))}
        </Row>
      )}

      {/* Steps 1-3: Form */}
      {currentStep >= 1 && selectedType && (
        <Row gutter={24}>
          <Col xs={24} lg={14}>
            {/* Meta form */}
            <Card title="Resource Identity" style={{ marginBottom: 16 }}>
              <Form form={metaForm} layout="vertical">
                <Row gutter={16}>
                  <Col span={12}>
                    <Form.Item
                      name="resource_name"
                      label="Resource Name"
                      rules={[
                        { required: true },
                        { pattern: /^[a-z0-9\-_]+$/, message: 'Lowercase, hyphens only' },
                      ]}
                    >
                      <Input placeholder="prod-vpc-us-east" />
                    </Form.Item>
                  </Col>
                  <Col span={12}>
                    <Form.Item name="environment" label="Environment" rules={[{ required: true }]}>
                      <Select>
                        <Option value="production">Production</Option>
                        <Option value="staging">Staging</Option>
                        <Option value="development">Development</Option>
                        <Option value="sandbox">Sandbox</Option>
                      </Select>
                    </Form.Item>
                  </Col>
                </Row>
                <Row gutter={16}>
                  <Col span={8}>
                    <Form.Item name="owner" label="Owner" rules={[{ required: true }]}>
                      <Input placeholder="team-platform" />
                    </Form.Item>
                  </Col>
                  <Col span={8}>
                    <Form.Item name="cost_center" label="Cost Center" rules={[{ required: true }]}>
                      <Input placeholder="CC-1234" />
                    </Form.Item>
                  </Col>
                  <Col span={8}>
                    <Form.Item name="business_unit" label="Business Unit" rules={[{ required: true }]}>
                      <Input placeholder="Engineering" />
                    </Form.Item>
                  </Col>
                </Row>
              </Form>
            </Card>

            {/* Dynamic resource config form */}
            <Card title={`Configure: ${selectedType.display_name}`} style={{ marginBottom: 16 }}>
              <Form form={mainForm} layout="vertical">
                {selectedType.fields.map((field) => (
                  <DynamicField key={field.name} field={field} />
                ))}
              </Form>
            </Card>

            <Space>
              <Button onClick={() => { setCurrentStep(0); setSelectedType(null); }}>
                Back
              </Button>
              <Button type="primary" onClick={handlePreview} loading={loading && currentStep === 1}>
                Preview Terraform
              </Button>
              {preview && (
                <Button type="primary" onClick={handleSubmit} loading={loading && currentStep === 2}>
                  Submit Request
                </Button>
              )}
            </Space>
          </Col>

          {/* Right panel: compliance + preview */}
          <Col xs={24} lg={10}>
            <Card title={<><SafetyCertificateOutlined style={{ color: '#52c41a' }} /> Compliance Profile</>} style={{ marginBottom: 16 }}>
              {selectedType.compliance_hints.map((hint, i) => (
                <div key={i} style={{ padding: '8px 0', borderBottom: i < selectedType.compliance_hints.length - 1 ? '1px solid #f0f0f0' : 'none' }}>
                  <CheckCircleOutlined style={{ color: '#52c41a', marginRight: 8 }} />
                  <Text style={{ fontSize: 13 }}>{hint}</Text>
                </div>
              ))}
            </Card>

            {loading && currentStep === 2 && (
              <Card>
                <div style={{ textAlign: 'center', padding: 24 }}>
                  <Spin size="large" />
                  <div style={{ marginTop: 16 }}>Generating Terraform...</div>
                </div>
              </Card>
            )}

            {preview && (
              <Card
                title={<><CodeOutlined /> Generated Terraform</>}
                extra={
                  <Button size="small" onClick={() => navigator.clipboard.writeText(preview.terraform_code)}>
                    Copy
                  </Button>
                }
              >
                <pre style={{
                  background: '#0d1117',
                  color: '#e6edf3',
                  padding: 16,
                  borderRadius: 8,
                  fontSize: 11,
                  overflow: 'auto',
                  maxHeight: 400,
                  margin: 0,
                }}>
                  {preview.terraform_code}
                </pre>
              </Card>
            )}
          </Col>
        </Row>
      )}
    </div>
  );
};

export default ProvisioningPage;
