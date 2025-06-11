import { HtmlNode, HtmlNodeModel } from '@logicflow/core';

class sensorNode extends HtmlNode {
  setHtml(rootEl) {
    const { properties } = this.props.model;

    const el = document.createElement('div');
    el.className = 'uml-wrapper';
    // Placeholder SVG Icon
    const icon = `<svg t="1745309129868" class="icon" viewBox="0 0 1024 1024" version="1.1" xmlns="http://www.w3.org/2000/svg" p-id="956" width="64" height="64"><path d="M703.146667 576.853333c-34.133333-68.266667-109.226667-116.053333-191.146667-116.053333s-157.013333 47.786667-191.146667 116.053333h382.293334zM723.626667 525.653333c-6.826667 0-13.653333-3.413333-20.48-10.24-10.24-10.24-10.24-27.306667 3.413333-37.546666l58.026667-51.2c10.24-10.24 27.306667-10.24 37.546666 3.413333 10.24 10.24 10.24 27.306667-3.413333 37.546667l-58.026667 51.2c-6.826667 6.826667-13.653333 6.826667-17.066666 6.826666zM624.64 453.973333c-3.413333 0-6.826667 0-10.24-3.413333-13.653333-6.826667-20.48-20.48-13.653333-34.133333l37.546666-85.333334c6.826667-13.653333 20.48-20.48 34.133334-13.653333 13.653333 6.826667 20.48 20.48 13.653333 34.133333L648.533333 436.906667c-3.413333 10.24-13.653333 17.066667-23.893333 17.066666z" p-id="957" fill="#1296db"></path><path d="M512 423.253333c-13.653333 0-27.306667-10.24-27.306667-27.306666V286.72c0-13.653333 10.24-27.306667 27.306667-27.306667s27.306667 10.24 27.306667 27.306667v109.226667c-3.413333 17.066667-13.653333 27.306667-27.306667 27.306666zM300.373333 525.653333c-6.826667 0-13.653333-3.413333-17.066666-6.826666l-58.026667-51.2c-10.24-10.24-10.24-27.306667-3.413333-37.546667 10.24-10.24 27.306667-10.24 37.546666-3.413333L317.44 477.866667c10.24 10.24 10.24 27.306667 3.413333 37.546666-3.413333 6.826667-10.24 10.24-20.48 10.24zM399.36 453.973333c-10.24 0-20.48-6.826667-23.893333-17.066666l-37.546667-85.333334c-6.826667-13.653333 0-30.72 13.653333-34.133333 13.653333-6.826667 30.72 0 34.133334 13.653333l37.546666 85.333334c6.826667 13.653333 0 30.72-13.653333 34.133333-3.413333 3.413333-6.826667 3.413333-10.24 3.413333z" p-id="958" fill="#1296db"></path><path d="M812.373333 692.906667H211.626667c-23.893333 0-40.96-17.066667-40.96-40.96s17.066667-40.96 40.96-40.96h600.746666c23.893333 0 40.96 17.066667 40.96 40.96s-17.066667 40.96-40.96 40.96z" p-id="959" fill="#1296db"></path></svg>`
    const html = `
      <div>
        <div class="uml-headExport">
                    ${icon}
                    <div>传感设备</div>
        </div>
      </div>
    `;
    el.innerHTML = html;
    rootEl.innerHTML = '';
    rootEl.appendChild(el);
    // @ts-ignore
    window.stop = (ev) => {
      ev.stopPropagation();
    };
    // @ts-ignore
    window.setData = () => {
      const { graphModel, model } = this.props;
      graphModel.eventCenter.emit('custom:sensor-click', model);
    };
  }
}

class sensorNodeModel extends HtmlNodeModel {
  getNodeStyle() {
    const style = super.getNodeStyle();
    style.strokeWidth = 0.1;
    return style;
  }
  initNodeData(data) {
    super.initNodeData(data);
    this.text.editable = false;
    this.width = 120;
    this.height = 100;
    // No connection rules by default
    this.sourceRules = [];
    this.targetRules = [];
  }
  setAttributes() {
    let that = this;
  }
}

export default {
  type: 'sensor-node',
  view: sensorNode,
  model: sensorNodeModel,
};