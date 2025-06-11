import { HtmlNode, HtmlNodeModel } from '@logicflow/core';

class subscriberNode extends HtmlNode {
  setHtml(rootEl) {
    const { properties } = this.props.model;

    const el = document.createElement('div');
    el.className = 'uml-wrapper';
    // Placeholder SVG Icon
    const icon = `<svg t="1745310037120" class="icon" viewBox="0 0 1024 1024" version="1.1" xmlns="http://www.w3.org/2000/svg" p-id="6200" width="64" height="64"><path d="M456.704 508.416c95.232 0 192.512-93.696 192.512-193.024s-92.16-200.192-187.904-200.192C366.08 115.2 271.36 218.624 271.36 317.952s90.112 190.464 185.344 190.464z m41.984 41.472H308.224c-47.616 0-119.296 25.088-142.848 99.328-24.064 74.24-24.064 74.24-47.616 148.992-11.776 37.376 162.816 56.32 336.384 55.808 57.856 0 18.432-47.616 18.432-107.52-0.512-137.216 116.224-196.608 26.112-196.608z" p-id="6201" fill="#1296db"></path><path d="M758.784 492.032c-115.712 0-209.92 93.696-209.92 209.92s93.696 209.92 209.92 209.92 209.92-93.696 209.92-209.92-93.696-209.92-209.92-209.92z m114.688 219.136c-3.072 4.608-8.192 7.68-13.824 7.68h-167.936l44.032 44.032c5.632 5.632 5.632 14.336 0 19.968s-14.336 5.632-19.968 0L645.12 712.192c-5.632-5.632-5.632-14.336 0-19.968l70.656-70.656c5.632-5.632 14.336-5.632 19.968 0 2.56 2.56 4.096 6.144 4.096 10.24 0 3.584-1.536 7.168-4.096 10.24l-44.032 44.032h167.936c5.632 0 10.752 3.072 13.824 7.68 2.048 2.56 3.584 5.632 3.584 9.216 0 2.56-1.024 5.632-3.584 8.192z" fill="#1296db" p-id="6202"></path></svg>`
    const html = `
      <div>
        <div class="uml-headExport">
                    ${icon}
                    <div>订阅者</div>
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
      graphModel.eventCenter.emit('custom:subscriber-click', model);
    };
  }
}

class subscriberNodeModel extends HtmlNodeModel {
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
  type: 'subscriber-node',
  view: subscriberNode,
  model: subscriberNodeModel,
};