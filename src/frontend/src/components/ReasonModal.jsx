import React, { useState } from 'react';
import { useApp } from '../app/context.js';
import { Button } from './common.jsx';
import { Modal } from './Modal.jsx';

export function ReasonModal({ config, onClose }) {
  const { run } = useApp();
  const [reason, setReason] = useState('');
  return (
    <Modal title={config.title} onClose={onClose}>
      <p className="muted">{config.description}</p>
      <form
        onSubmit={async (event) => {
          event.preventDefault();
          if (await run({ ...config.command, reason }, config.success || '操作已完成')) onClose();
        }}
      >
        <label className="field">
          {config.optional ? '原因（选填）' : '处理原因'}
          <textarea
            required={!config.optional}
            maxLength={300}
            rows={4}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            placeholder="说明具体原因，方便相关同学了解处理结果"
          />
        </label>
        <div className="modal-actions">
          <Button type="button" variant="secondary" onClick={onClose}>
            暂不操作
          </Button>
          <Button variant={config.danger ? 'danger' : 'primary'}>
            {config.confirm || '确认提交'}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
